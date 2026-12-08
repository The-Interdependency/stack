#!/python/bin/python3.13
"""PID 1: observe dispatch, build the successor, read back the disk, and kexec."""
import ctypes
import itertools
import json
import os
from pathlib import Path
import signal
import struct
import sys
import time
import traceback

sys.path.insert(0,'/kit/src')
from composer import DIGEST, compose_image, frame, inner, read_disk, select_and_compile, SPAN
C=ctypes.CDLL(None,use_errno=True)

def emit(event,**fields):
    print('HARNESS '+json.dumps(dict(event=event,**fields),sort_keys=True),flush=True)

def checked(status,where):
    if status<0: raise OSError(ctypes.get_errno(),where+': '+os.strerror(ctypes.get_errno()))
    return status

def mount(name,path):
    checked(C.mount(name.encode(),path.encode(),name.encode(),0,None),'mount '+path)

def read_count(fd,n):
    data=b''
    while len(data)<n:
        piece=os.read(fd,n-len(data))
        if not piece: raise EOFError('worker closed pipe')
        data+=piece
    return data

def dispatch(order):
    """Parent wakes all workers at a higher priority, then blocks. Workers report from user space."""
    ack_r,ack_w=os.pipe(); out_r,out_w=os.pipe()
    kids={}; signals={}
    for name in 'ABC':
        r,w=os.pipe()
        pid=os.fork()
        if pid==0:
            try:
                os.close(w);os.close(out_r);os.close(ack_r)
                os.sched_setscheduler(0,os.SCHED_FIFO,os.sched_param(20))
                os.write(ack_w,name.encode())
                read_count(r,1)
                os.write(out_w,name.encode())
                os._exit(0)
            except BaseException:
                traceback.print_exc()
                os._exit(90)
        os.close(r);kids[name]=pid;signals[name]=w
    os.close(ack_w);os.close(out_w)
    if sorted(read_count(ack_r,3))!=sorted(b'ABC'): raise ValueError('worker setup')
    os.close(ack_r)
    for n,pid in kids.items():
        state=Path(f'/proc/{pid}/stat').read_text().split(') ')[1].split()[0]
        if state!='S' or os.sched_getparam(pid).sched_priority!=20: raise ValueError('worker not blocked at priority 20')
    os.sched_setscheduler(0,os.SCHED_FIFO,os.sched_param(60))
    try:
        for n in order: os.write(signals[n],b'!')
        got=read_count(out_r,3).decode()
    finally:
        os.sched_setscheduler(0,os.SCHED_OTHER,os.sched_param(0))
    for fd in signals.values(): os.close(fd)
    os.close(out_r)
    for pid in kids.values():
        if os.waitpid(pid,0)[1]!=0: raise RuntimeError('worker did not exit normally')
    return got

def check_private_page():
    r,w=os.pipe()
    pid=os.fork()
    if pid==0:
        os.close(w)
        address=struct.unpack('<Q',read_count(r,8))[0]
        # The page exists only in the parent address space.
        ctypes.string_at(address,1)
        os._exit(91)
    os.close(r)
    C.mmap.restype=ctypes.c_void_p
    page=C.mmap(ctypes.c_void_p(0x2300000000),4096,3,0x100022,-1,0)
    if page!=0x2300000000: raise RuntimeError(f'unexpected mapping: {page}')
    ctypes.memset(page,0x51,1)
    os.write(w,struct.pack('<Q',page));os.close(w)
    _,st=os.waitpid(pid,0)
    if not os.WIFSIGNALED(st) or os.WTERMSIG(st)!=signal.SIGSEGV or ctypes.string_at(page,1)!=b'Q':
        raise RuntimeError('private page test failed')
    checked(C.munmap(ctypes.c_void_p(page),4096),'munmap')
    return 'child SIGSEGV, parent byte 0x51'

def boot():
    if os.getpid()!=1: raise RuntimeError('guest PID 1 only')
    mount('proc','/proc');mount('sysfs','/sys');mount('devtmpfs','/dev')
    arch=os.uname().machine
    boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    for _ in range(250):
        if Path('/dev/vda').exists() and Path('/dev/vdb').exists():break
        time.sleep(.02)
    devices={Path(f'/sys/block/{d}/ro').read_text().strip():'/dev/'+d for d in ('vda','vdb')}
    with open(devices['0'],'r+b',buffering=0) as disk:
        meta,image=read_disk(disk)
        if arch!=meta['arch']: raise ValueError('wrong guest architecture')
        gen=meta['generation']
        emit('boot',pid=os.getpid(),arch=arch,release=os.uname().release,boot_id=boot_id,
             generation=gen,sha256=DIGEST(image),rule=meta['rule'],cores=os.cpu_count())
        trials=[]
        for _ in range(3):
            for seq in itertools.permutations('ABC'):
                order=''.join(seq)
                got=dispatch(order)
                trials.append([order,got])
        emit('dispatch',generation=gen,pairs=trials)
        if any(y!=(x if meta['rule']=='oldest' else x[::-1]) for x,y in trials):
            raise RuntimeError('observed dispatch disagrees with requested policy')
        emit('isolation',generation=gen,observed=check_private_page())
        if gen==1:
            if meta['parent_boot_id']==boot_id: raise RuntimeError('kernel failed to reboot')
            emit('completed',birth=meta['parent_boot_id'],successor=boot_id)
            os.sync(); checked(C.reboot(0x4321fedc),'poweroff'); return
        if gen!=0: raise ValueError('unexpected generation')
        # This is the single controlled edit to the scheduling requirement.
        next_rule='newest'
        code,record=select_and_compile(arch,next_rule,'/bin/as')
        successor=compose_image(image,meta,code)
        if len(successor)!=len(image) or successor==image: raise RuntimeError('no rebuilt image')
        next_meta=dict(meta,sha256=DIGEST(successor),generation=1,rule=next_rule,parent_boot_id=boot_id)
        disk.seek(4096);disk.write(successor);os.fsync(disk.fileno())
        disk.seek(0);disk.write(frame(next_meta));os.fsync(disk.fileno())
        stored,verified=read_disk(disk)
        emit('rebuilt',pid=os.getpid(),arch=arch,core=stored['core_sha256'],input_sha256=DIGEST(image),
             output_sha256=DIGEST(verified),**record)
        kernel=Path('/tmp/next-kernel');kernel.write_bytes(verified)
    # The same immutable initramfs is supplied to both kernel generations.
    length=meta['initrd_length']
    with open(devices['1'],'rb',buffering=0) as drive: initrd=drive.read(length)
    if DIGEST(initrd)!=meta['initrd_sha256']: raise RuntimeError('unexpected initramfs')
    archive=Path('/tmp/initrd');archive.write_bytes(initrd)
    cmd=Path('/proc/cmdline').read_bytes().strip()+b'\0'
    with kernel.open('rb') as k, archive.open('rb') as i:
        sysno={'x86_64':320,'aarch64':294}[arch]
        checked(C.syscall(sysno,k.fileno(),i.fileno(),len(cmd),ctypes.c_char_p(cmd),0),'kexec_file_load')
    emit('reboot',method='kexec',image=DIGEST(verified),initramfs=DIGEST(initrd))
    os.sync(); checked(C.reboot(0x45584543),'reboot into successor')

if __name__=='__main__':
    try: boot()
    except BaseException:
        traceback.print_exc();sys.stderr.flush();print('HARNESS_FAILURE',flush=True)
        os.sync();C.reboot(0x4321fedc)
