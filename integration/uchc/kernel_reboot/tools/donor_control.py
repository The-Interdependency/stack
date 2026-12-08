"""Prove selection follows recovered operations even when a donor symbol changes."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import composer

def check(arch, assembler):
    original=composer.ROOT
    source=(original/'parts/dlist.h').read_text()
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        (root/'parts').mkdir()
        path=root/'parts/dlist.h'
        baseline,_=composer.select_and_compile(arch,'newest',assembler)
        try:
            composer.ROOT=root
            path.write_text(source.replace('sys_dlist_prepend','sys_dlist_alternative'))
            candidate,record=composer.select_and_compile(arch,'newest',assembler)
            if candidate!=baseline or record['donor']!='sys_dlist_alternative':
                raise ValueError('symbol rename changed synthesis')
            # Replace the complete prepend body with append's actual body.
            import re
            def body(name):
                return re.search(r'(static inline void '+name+r'\([^)]*\)\s*\{)([^}]+)\}',source)
            a=body('sys_dlist_append'); b=body('sys_dlist_prepend')
            path.write_text(source[:b.start(2)]+a.group(2)+source[b.end(2):])
            try:composer.select_and_compile(arch,'newest',assembler)
            except ValueError as e:
                if str(e)!='no unique implementation of requested rule':raise
            else:raise RuntimeError('wrong behavior accepted')
        finally: composer.ROOT=original
    return {'renamed_source':'selected by behavior; machine code identical',
            'replaced_prepend_body_with_append':'newest-first assembly refused'}
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--arch', choices=('x86_64', 'aarch64'), default='x86_64')
    parser.add_argument('--as', dest='assembler', default='as')
    args = parser.parse_args()
    print(json.dumps(check(args.arch, args.assembler), indent=2))
