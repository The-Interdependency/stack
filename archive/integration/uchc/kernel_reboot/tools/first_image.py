"""Perform the first native link and populate the persistent guest boot disk."""
import argparse
import json
from pathlib import Path
import struct
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from composer import *
from imagepack import stored_gzip
def initial(arch,build,assembler,out,rd):
    if arch=='x86_64':
        boot=build/'arch/x86/boot';base=(boot/'bzImage').read_bytes()
        packed=(boot/'compressed/vmlinux.bin.gz').read_bytes()
        if base.count(packed)!=1:raise ValueError('cannot locate kernel gzip member')
        meta={'gzip_start':base.index(packed),'gzip_length':len(packed)}
        if stored_gzip(inner(base,meta))!=packed:raise ValueError('unexpected x86 kernel compression')
    else:
        base=(build/'arch/arm64/boot/Image').read_bytes();meta={}
    # Resolve the kernel symbol from the link map, independent of the byte pattern.
    symbols={s[2]:int(s[0],16) for line in (build/'System.map').read_text().splitlines() if len(s:=line.split())==3}
    addr=symbols['uchc_enqueue_wake'];payload=inner(base,meta)
    if arch=='x86_64':
        off=struct.unpack_from('<Q',payload,32)[0];sz,n=struct.unpack_from('<HH',payload,54)
        locations=[]
        for i in range(n):
            ty,_,pos,virt,_,filesz,_,_=struct.unpack_from('<IIQQQQQQ',payload,off+i*sz)
            if ty==1 and virt<=addr and addr+SPAN<=virt+filesz:locations.append(pos+addr-virt)
        if len(locations)!=1: raise ValueError('ELF function address ambiguous')
        offset=locations[0]
    else: offset=addr-symbols['_text']
    if payload[offset:offset+SPAN]!=b'\xcc'*SPAN:raise ValueError('linker slot differs')
    meta.update(arch=arch,offset=offset,generation=0,rule='oldest',length=len(base),
                initrd_sha256=DIGEST(rd.read_bytes()),initrd_length=rd.stat().st_size)
    meta['core_sha256']=immutable_digest(base,meta)
    code,record=select_and_compile(arch,'oldest',assembler)
    first=compose_image(base,meta,code);meta['sha256']=DIGEST(first)
    out.mkdir(exist_ok=True,parents=True)
    (out/'first.kernel').write_bytes(first)
    (out/'first.json').write_text(json.dumps(dict(meta=meta,compiler=record),indent=2)+'\n')
    with (out/'disk.raw').open('wb') as f:
        f.write(frame(meta));f.write(first);f.truncate((f.tell()+511)//512*512)
    with (out/'initrd.disk').open('wb') as f:
        f.write(rd.read_bytes());f.truncate((f.tell()+511)//512*512)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('arch','build','assembler','out','initrd'): p.add_argument(name)
    a=p.parse_args();initial(a.arch,Path(a.build),a.assembler,Path(a.out),Path(a.initrd))
