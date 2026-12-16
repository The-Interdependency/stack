"""Run on a machine with QEMU system emulation installed. Only a fresh temporary disk is written."""
import argparse
import json
import shutil
from pathlib import Path
import sys
import tempfile
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'src')]
from boot import launch
from composer import DIGEST, frame, read_disk
from collections import Counter
from itertools import permutations
from validate import verify

def replay(arch,control,output=None):
    d=ROOT/'images'/arch
    first=d/'first.kernel'; initial=json.loads((d/'first.json').read_text())
    rd=ROOT/'images'/(arch+'.cpio.gz')
    if DIGEST(first.read_bytes())!=initial['meta']['sha256'] or DIGEST(rd.read_bytes())!=initial['meta']['initrd_sha256']:
        raise ValueError('input integrity check failed')
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp);disk=tmp/'disk';archive=tmp/'archive';log=tmp/'serial'
        meta=initial['meta'].copy()
        if control: meta['rule']='newest'   # keep the first kernel unchanged
        for path,data in [(disk,frame(meta)+first.read_bytes()),(archive,rd.read_bytes())]:
            path.write_bytes(data+b'\0'*(-len(data)%512))
        events = launch(arch,first,rd,disk,archive,log)
        if control:
            lines=log.read_text().splitlines()
            orders = Counter({''.join(p): 3 for p in permutations('ABC')})
            if ([x['event'] for x in events]!=['boot','dispatch'] or
                    events[0]['arch'] != arch or events[0]['rule'] != 'newest' or
                    events[0]['sha256'] != initial['meta']['sha256'] or
                    Counter(a for a, _ in events[1]['pairs']) != orders or not all(a==b for a,b in events[1]['pairs']) or
                    'RuntimeError: observed dispatch disagrees with requested policy' not in lines):
                raise RuntimeError('incorrect rule label did not produce the expected falsification')
            return {'arch':arch,'control':'oldest executable with newest label','observed':'all 18 remained oldest; mismatch rejected'},log.read_text()
        if not events or events[-1]['event'] != 'completed':
            raise RuntimeError(f'guest did not complete: {log.read_text()[-1800:]}')
        result = verify(arch,first,initial,rd,disk,log)
        if output:
            output.mkdir(exist_ok=True, parents=True)
            with disk.open('rb') as stream:
                _, successor = read_disk(stream)
            (output / f'{arch}-successor.kernel').write_bytes(successor)
            # The host promoter reopens the guest's header and kernel together.
            shutil.copyfile(disk, output / f'{arch}-guest.disk')
        return result,log.read_text()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('arch',choices=['x86_64','aarch64','both'])
    p.add_argument('--control',action='store_true');p.add_argument('--output',type=Path)
    args=p.parse_args()
    for arch in (['x86_64','aarch64'] if args.arch=='both' else [args.arch]):
        result,log=replay(arch,args.control,args.output)
        print(json.dumps(result,indent=2))
        if args.output:
            args.output.mkdir(exist_ok=True,parents=True)
            name=arch+('-control' if args.control else '')
            (args.output/(name+'.log')).write_text(log)
            (args.output/(name+'.json')).write_text(json.dumps(result,indent=2)+'\n')
