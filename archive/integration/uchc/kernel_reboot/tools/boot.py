"""Launch exactly one QEMU process. It receives only the first kernel and a writable guest disk."""
import argparse
import json
import os
from pathlib import Path
import subprocess

def launch(arch,first,initrd,disk,archive,log):
    qemu='qemu-system-x86_64' if arch=='x86_64' else 'qemu-system-aarch64'
    args=[qemu,'-machine','pc,accel=tcg' if arch=='x86_64' else 'virt,accel=tcg,gic-version=2',
          '-cpu','max' if arch=='x86_64' else 'cortex-a57','-m','768M','-smp','1','-display','none',
          '-nodefaults','-serial','stdio','-monitor','none','-nic','none','-no-reboot',
          '-kernel',str(first),'-initrd',str(initrd)]
    if os.getenv('QEMU_DATA_DIR'): args+=['-L',os.environ['QEMU_DATA_DIR']]
    if arch=='x86_64' and os.getenv('QEMU_BIOS'): args+=['-bios',os.environ['QEMU_BIOS']]
    device='virtio-blk-pci' if arch=='x86_64' else 'virtio-blk-device'
    for n,(file,ro) in enumerate([(disk,False),(archive,True)]):
        args+=['-drive',f'if=none,file={file},format=raw,id=d{n}'+(',readonly=on' if ro else ''),
               '-device',device+f',drive=d{n}']
    console='ttyS0' if arch=='x86_64' else 'ttyAMA0'
    args+=['-append',f'console={console},115200 rdinit=/init panic=-1 nokaslr loglevel=6']
    with log.open('wb') as f:
        rc=subprocess.run(args,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,timeout=240).returncode
    if rc: raise RuntimeError(f'QEMU exited {rc}: {log.read_text(errors="replace")[-1600:]}')
    events=[json.loads(s.partition('HARNESS ')[2]) for s in log.read_text(errors='replace').splitlines()
            if s.startswith('HARNESS {')]
    return events
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('arch','first','initrd','disk','archive','log'):p.add_argument(name)
    x=p.parse_args();launch(x.arch,*map(Path,(x.first,x.initrd,x.disk,x.archive,x.log)))
