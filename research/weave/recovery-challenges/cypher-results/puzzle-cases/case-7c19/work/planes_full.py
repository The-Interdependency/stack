# plane j = bit j of every byte of case.bin, in file order (N bits). fwd = packed MSB-first; rev = reversed bit order then packed MSB-first.
import numpy as np, hashlib
d=np.fromfile('case.bin',dtype=np.uint8); N=len(d)
for j in range(8):
    p=((d>>j)&1).astype(np.uint8)
    r=p[::-1]
    for nm,x in (("fwd",p),("rev",r)):
        pk=np.packbits(x,bitorder='big')  # last byte padded with zeros (N%8=7)
        pk.tofile(f'work/plane{j}_{nm}.bin')
    rv=np.packbits(r,bitorder='big')
    print(j,"rev head:",bytes(rv[:40]),"\n   rev tail:",bytes(rv[-40:]))
