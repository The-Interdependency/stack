"""Pack the harness, native assembler and unmodified UCHC/UCNS modules as Linux PID 1."""
import argparse
import gzip
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import tempfile

def build(arch,python,sysroot,out):
    kit=Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        def copy(src,dst):
            dst=root/dst.lstrip('/')
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,dst);shutil.copymode(src,dst)
        for sub in ('dev','proc','sys','tmp'): (root/sub).mkdir()
        copy(python/'bin/python3.13','/python/bin/python3.13')
        std=python/'lib/python3.13'
        for p in std.rglob('*'):
            if p.is_file() and not set(p.relative_to(std).parts)&{'__pycache__','site-packages','test','tests','ensurepip','idlelib','tkinter'}:
                copy(p,'/python/lib/python3.13/'+str(p.relative_to(std)))
        for sub in ('src','build_deps','parts'):
            for p in (kit/sub).rglob('*'):
                if p.is_file() and '__pycache__' not in p.parts:
                    copy(p,'/kit/'+str(p.relative_to(kit)))
        copy(kit/'src/guest.py','/init');(root/'init').chmod(0o755)
        gnu={'aarch64':'aarch64-linux-gnu','x86_64':'x86_64-linux-gnu'}[arch]
        base=sysroot/'usr/lib'/gnu
        assembler=sysroot/'usr/bin'/(gnu+'-as')
        copy(assembler,'/bin/as')
        loader='ld-linux-aarch64.so.1' if arch=='aarch64' else 'ld-linux-x86-64.so.2'
        copy(base/loader,('/lib/' if arch=='aarch64' else '/lib64/')+loader)
        queue=[assembler,python/'bin/python3.13',*std.glob('lib-dynload/*.so')]
        seen=set()
        while queue:
            p=queue.pop()
            dyn=subprocess.run(['readelf','-d',p],capture_output=True,text=True,check=True).stdout
            for name in re.findall(r'Shared library: \[([^]]+)\]',dyn):
                if name in seen:continue
                seen.add(name)
                source=base/name
                if not source.is_file(): source=python/'lib'/name
                copy(source,'/lib/'+gnu+'/'+name)
                queue.append(source)
        # Linux newc archive, including a console before devtmpfs is mounted.
        with gzip.GzipFile(str(out),'wb',mtime=0,compresslevel=4) as gz:
            ino=0
            def entry(name,mode,payload=b'',rmaj=0,rmin=0):
                nonlocal ino
                ino+=1
                fields=[ino,mode,0,0,1,0,len(payload),0,0,rmaj,rmin,len(name.encode())+1,0]
                header=b'070701'+b''.join(f'{x:08x}'.encode() for x in fields)+name.encode()+b'\0'
                gz.write(header+b'\0'*(-len(header)%4)+payload+b'\0'*(-len(payload)%4))
            for p in sorted(root.rglob('*')):
                entry(str(p.relative_to(root)),p.stat().st_mode,p.read_bytes() if p.is_file() else b'')
            entry('dev/console',stat.S_IFCHR|0o600,rmaj=5,rmin=1)
            entry('dev/null',stat.S_IFCHR|0o666,rmaj=1,rmin=3)
            entry('dev/urandom',stat.S_IFCHR|0o666,rmaj=1,rmin=9)
            entry('dev/random',stat.S_IFCHR|0o666,rmaj=1,rmin=8)
            entry('TRAILER!!!',0)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('arch');p.add_argument('python',type=Path);p.add_argument('sysroot',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();build(a.arch,a.python,a.sysroot,a.out)
