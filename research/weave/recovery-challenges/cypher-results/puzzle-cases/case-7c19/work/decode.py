#!/usr/bin/env python3
"""Decode case.bin into its four payload streams.
Model: for pair (a,b) in [(7,0),(3,4),(1,6),(5,2)], payload bitstream =
  bit a of case.bin bytes 0..N-1 (file order) followed by bit b of bytes N-1..0 (reverse order),
  packed MSB-first into bytes. N = len(case.bin) = 17,745,071, so each stream holds 2N bits
  = 4,436,267 whole bytes + 6 leftover bits."""
import numpy as np, hashlib, sys
src = sys.argv[1] if len(sys.argv) > 1 else '../case.bin'
d = np.fromfile(src, dtype=np.uint8); N = len(d)
names = {(7,0):'recovered_bible.txt',(3,4):'recovered_pip.pyz',(1,6):'recovered_video.mp4',(5,2):'recovered_image.jpg'}
for (a,b),fn in names.items():
    bits = np.concatenate([(d>>a)&1, ((d>>b)&1)[::-1]]).astype(np.uint8)
    n = len(bits)//8
    s = np.packbits(bits[:n*8], bitorder='big').tobytes()
    open(fn,'wb').write(s)
    print(f"{fn}: pair bit{a}->bit{b}, {len(s)} bytes, leftover bits {''.join(map(str,bits[n*8:]))}, sha256 {hashlib.sha256(s).hexdigest()}")
