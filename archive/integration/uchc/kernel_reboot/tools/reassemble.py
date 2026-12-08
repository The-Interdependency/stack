"""Rebuild either kernel from the immutable core and the bundled source operation catalog."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from composer import DIGEST, compose_image, immutable_digest, select_and_compile
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('arch',choices=('x86_64','aarch64'))
    p.add_argument('rule',choices=('oldest','newest'))
    p.add_argument('output',type=Path);p.add_argument('--as',dest='assembler',default='as')
    args=p.parse_args()
    folder=ROOT/'images'/args.arch
    meta=json.loads((folder/'first.json').read_text())['meta']
    image=(folder/'first.kernel').read_bytes()
    if DIGEST(image)!=meta['sha256'] or immutable_digest(image,meta)!=meta['core_sha256']:
        raise ValueError('input image mismatch')
    neutral=compose_image(image,meta,b'')
    code,record=select_and_compile(args.arch,args.rule,args.assembler)
    rebuilt=compose_image(neutral,meta,code)
    expected=(folder/('first.kernel' if args.rule=='oldest' else 'successor.kernel')).read_bytes()
    if rebuilt!=expected: raise ValueError('recompilation differs from captured kernel')
    with args.output.open('xb') as f: f.write(rebuilt)
    print(json.dumps({'arch':args.arch,'rule':args.rule,'selected':record['donor'],'sha256':DIGEST(rebuilt)}))
