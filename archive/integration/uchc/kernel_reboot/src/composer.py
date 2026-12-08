"""Compile a queue behavior from donor-source UCHC records into a freestanding leaf."""
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build_deps"))
from uchc_construction.records import encode_record, decode_record

NATIVE = {"ucns_source_root": ROOT / "build_deps/native"}
from imagepack import inner, wrapped

SPAN = 128
FIELD = {"head": 0, "next": 0, "tail": 8, "prev": 8}
DIGEST = lambda b: hashlib.sha256(b).hexdigest()

def construct_and_open(value):
    packet = encode_record(value, **NATIVE)
    # Reopen the serialized native graph. Output operands come only from this call.
    wire = json.dumps(packet,sort_keys=True,separators=(',',':')).encode()
    return decode_record(json.loads(wire), **NATIVE), DIGEST(wire)

def read_donor():
    source = (ROOT / "parts/dlist.h").read_text()
    layout=re.search(r'struct _dnode\s*\{(.*?)\n\};',source,re.S).group(1)
    layout=re.sub(r'/\*.*?\*/','',layout,flags=re.S)
    unions = re.findall(r'union\s*\{([^}]+)\}',layout)
    if [re.findall(r'\*(\w+)\s*;',u) for u in unions] != [['head','next'],['tail','prev']]:
        raise ValueError("incompatible donor node layout")
    candidates=[]
    pattern=r'static inline void (sys_dlist_\w+)\(sys_dlist_t \*list, sys_dnode_t \*node\)\s*\{([^}]+)\}'
    for name,body in re.findall(pattern,source):
        instructions=[]
        for stmt in body.split(';'):
            stmt=stmt.strip()
            if not stmt: continue
            load=re.fullmatch(r'sys_dnode_t \*const (\w+) = (\w+)->(\w+)',stmt)
            store=re.fullmatch(r'(\w+)->(\w+) = (\w+)',stmt)
            if not (load or store): break
            instructions.append(['load' if load else 'store',*(load or store).groups()])
        else:
            candidates.append({'name':name,'arguments':['list','node'],'instructions':instructions})
    return candidates

def execute_queue(part,sequence):
    mem={'list':['list','list']}
    for node in sequence:
        mem[node]=[None,None]
        regs={'list':'list','node':node}
        for op,x,y,z in part['instructions']:
            if op=='load': regs[x]=mem[regs[y]][FIELD[z]//8]
            else: mem[regs[x]][FIELD[y]//8]=regs[z]
    order=[]; p=mem['list'][0]
    while p!='list':
        if p in order or p is None: raise ValueError('broken list')
        order.append(p); p=mem[p][0]
    back=[]; p=mem['list'][1]
    while p!='list':
        if p in back or p is None: raise ValueError('broken reverse list')
        back.append(p);p=mem[p][1]
    if back!=order[::-1] or sorted(order)!=sorted(sequence): raise ValueError('lost list membership')
    return order

def target_asm(part,arch):
    names=({'list':'%rdi','node':'%rsi'} if arch=='x86_64' else {'list':'x0','node':'x1'})
    scratch=iter(['%rax','%rcx','%rdx'] if arch=='x86_64' else ['x2','x3','x4'])
    code=['.text','.globl queue_wakeup','queue_wakeup:']
    for op,x,y,z in part['instructions']:
        if op=='load':
            names[x]=next(scratch); disp=FIELD[z]
            code.append(f'movq {disp}({names[y]}), {names[x]}' if arch=='x86_64'
                        else f'ldr {names[x]}, [{names[y]}, #{disp}]')
        elif op=='store':
            disp=FIELD[y]
            code.append(f'movq {names[z]}, {disp}({names[x]})' if arch=='x86_64'
                        else f'str {names[z]}, [{names[x]}, #{disp}]')
        else: raise ValueError(op)
    return '\n'.join(code+['ret',''])

def section(elf,name):
    if elf[:6]!=b'\x7fELF\x02\x01': raise ValueError('ELF64 LE required')
    off=struct.unpack_from('<Q',elf,40)[0]
    size,count,strings=struct.unpack_from('<HHH',elf,58)
    headers=[struct.unpack_from('<IIQQQQIIQQ',elf,off+i*size) for i in range(count)]
    so,ss=headers[strings][4:6]; names=elf[so:so+ss]
    for h in headers:
        start=h[0]
        if names[start:names.index(0,start)]==name.encode(): return h
    raise KeyError(name)

def select_and_compile(arch,rule,assembler):
    policy,policy_id = construct_and_open({'eligible':'equal-priority real-time wakeups','first':rule})
    if policy['first'] not in ('oldest','newest'): raise ValueError('unknown policy')
    qualified=[]
    for raw in read_donor():
        part,identity=construct_and_open(raw)
        for seq in (list('ABC'),list('CAB'),list('BCAD')):
            expected=seq if policy['first']=='oldest' else seq[::-1]
            if execute_queue(part,seq)!=expected: break
        else: qualified.append((part,identity))
    if len(qualified)!=1: raise ValueError('no unique implementation of requested rule')
    part,identity=qualified[0]; asm=target_asm(part,arch)
    with tempfile.TemporaryDirectory() as tmp:
        obj=Path(tmp)/'wake.o'
        subprocess.run([assembler,'-o',str(obj),'-'],input=asm.encode(),check=True)
        elf=obj.read_bytes()
    machine=struct.unpack_from('<H',elf,18)[0]
    if machine!={'x86_64':62,'aarch64':183}[arch]: raise ValueError('assembler produced wrong architecture')
    h=section(elf,'.text'); code=elf[h[4]:h[4]+h[5]]
    if not 0<len(code)<=SPAN: raise ValueError('invalid link input')
    return code,dict(rule=rule,donor=part['name'],operation_record=identity,policy_record=policy_id,
                     native_bytes=code.hex(),assembly=asm)

def link(base,offset,code):
    if offset<0 or offset+SPAN>len(base): raise ValueError('slot outside image')
    return base[:offset]+code+b'\xcc'*(SPAN-len(code))+base[offset+SPAN:]

def compose_image(image,meta,code):
    return wrapped(image,meta,link(inner(image,meta),meta['offset'],code))

def immutable_digest(image,meta):
    return DIGEST(compose_image(image,meta,b''))

def frame(meta):
    data=json.dumps(meta,sort_keys=True).encode()
    if len(data)>4000: raise ValueError('header overflow')
    return data.ljust(4096,b'\0')

def read_disk(stream):
    stream.seek(0); meta=json.loads(stream.read(4096).rstrip(b'\0'))
    image=stream.read(meta['length'])
    if len(image)!=meta['length'] or DIGEST(image)!=meta['sha256']: raise ValueError('kernel image differs')
    if immutable_digest(image,meta)!=meta['core_sha256']: raise ValueError('kernel core differs')
    return meta,image
