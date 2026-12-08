#!/python/bin/python3.13
"""PID 1: observe dispatch, build the successor, read back the disk, and kexec."""
import ctypes
import errno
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
from composer import DIGEST, compose_image, frame, read_disk, select_and_compile
C=ctypes.CDLL(None,use_errno=True)

def diagnostic(text, stream=None):
    """A lost serial console must not terminate init, even during recovery."""
    try:
        print(text, file=stream, flush=True)
        return
    except (OSError, ValueError):
        pass
    try:
        fd = os.open('/dev/kmsg', os.O_WRONLY | os.O_NONBLOCK)
        try:
            os.write(fd, (text + '\n').encode())
        finally:
            os.close(fd)
    except OSError:
        pass


def emit(event,**fields):
    diagnostic('HARNESS '+json.dumps(dict(event=event,**fields),sort_keys=True))

def checked(status,where):
    if status<0: raise OSError(ctypes.get_errno(),where+': '+os.strerror(ctypes.get_errno()))
    return status

class TransitionFailure(OSError):
    def __init__(self, stage, error):
        super().__init__(error, f'{stage}: {os.strerror(error)}')
        self.stage = stage


def check_transition(status, stage):
    if status < 0:
        raise TransitionFailure(stage, ctypes.get_errno())


def poweroff():
    os.sync()
    check_transition(C.reboot(0x4321fedc), 'poweroff')


def optional_read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def supervise_failure(failure):
    """Keep init alive, reap adopted children and report from the same live boot."""
    boot_id = optional_read('/proc/sys/kernel/random/boot_id')
    status = optional_read('/proc/self/status') or ''
    fields = dict(line.split(':', 1) for line in status.splitlines() if ':' in line)
    identity = dict(boot_id=boot_id, pid=os.getpid(), stage=failure.stage)
    emit('transition_failed', **identity, errno=failure.errno,
         errno_name=errno.errorcode.get(failure.errno),
         cap_eff=fields.get('CapEff', '').strip() or None,
         cap_prm=fields.get('CapPrm', '').strip() or None,
         cap_bnd=fields.get('CapBnd', '').strip() or None,
         kexec_loaded=optional_read('/sys/kernel/kexec_loaded'))

    # Block SIGCHLD before draining zombies so no child exit can be lost
    # between waitpid and the blocking wait for another signal.
    children = {signal.SIGCHLD}
    signal.pthread_sigmask(signal.SIG_BLOCK, children)
    next_report = time.monotonic() + 1
    reaped = 0
    while True:
        try:
            while os.waitpid(-1, os.WNOHANG)[0] > 0:
                reaped += 1
        except ChildProcessError:
            pass
        now = time.monotonic()
        if now >= next_report:
            emit('pid1_alive', **identity, reaped=reaped)
            next_report = now + 60
        signal.sigtimedwait(children, max(0, next_report - now))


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
                diagnostic(traceback.format_exc().rstrip(), sys.stderr)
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

def observe_dispatch(policy, **identity):
    trials = []
    for _ in range(3):
        for seq in itertools.permutations('ABC'):
            order = ''.join(seq)
            trials.append([order, dispatch(order)])
    emit('dispatch', pairs=trials, **identity)
    if any(got != (wake if policy == 'oldest' else wake[::-1]) for wake, got in trials):
        raise RuntimeError('observed dispatch disagrees with requested policy')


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
    args = Path('/proc/cmdline').read_text().split()
    cold = [arg.partition('=')[2] for arg in args if arg.partition('=')[0] == 'uchc.cold']
    if cold:
        if len(cold) != 1 or cold[0] not in ('oldest', 'newest'):
            raise ValueError('invalid cold-boot rule')
        rule = cold[0]
        emit('cold_boot', pid=os.getpid(), arch=arch, boot_id=boot_id, rule=rule,
             cores=os.cpu_count(), release=os.uname().release)
        observe_dispatch(rule, boot_id=boot_id, rule=rule)
        emit('isolation', boot_id=boot_id, observed=check_private_page())
        emit('cold_completed', boot_id=boot_id, rule=rule)
        poweroff()
        return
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
        observe_dispatch(meta['rule'], generation=gen)
        emit('isolation',generation=gen,observed=check_private_page())
        if gen==1:
            if meta['parent_boot_id']==boot_id: raise RuntimeError('kernel failed to reboot')
            emit('completed',birth=meta['parent_boot_id'],successor=boot_id)
            poweroff()
            return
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
        check_transition(C.syscall(sysno,k.fileno(),i.fileno(),len(cmd),ctypes.c_char_p(cmd),0),'kexec_file_load')
    emit('reboot',method='kexec',image=DIGEST(verified),initramfs=DIGEST(initrd))
    os.sync()
    check_transition(C.reboot(0x45584543), 'reboot')


def main():
    if os.getpid() != 1:
        raise RuntimeError('guest PID 1 only')
    try:
        try:
            boot()
        except TransitionFailure:
            raise
        except Exception:
            diagnostic(traceback.format_exc().rstrip(), sys.stderr)
            diagnostic('HARNESS_FAILURE')
            poweroff()
    except TransitionFailure as failure:
        supervise_failure(failure)


if __name__ == '__main__':
    main()
