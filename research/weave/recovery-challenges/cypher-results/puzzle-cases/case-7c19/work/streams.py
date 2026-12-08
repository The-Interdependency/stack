# Stream for pair (a, 7-a): bits = plane a in file order, followed by plane 7-a in reverse file order. Packed MSB-first.
import numpy as np, hashlib
d=np.fromfile('case.bin',dtype=np.uint8); N=len(d)
for a in (7,3,1,5):
    b=7-a
    bits=np.concatenate([((d>>a)&1),((d>>b)&1)[::-1]]).astype(np.uint8)
    nfull=len(bits)//8
    s=np.packbits(bits[:nfull*8],bitorder='big')
    s.tofile(f'work/stream_{a}{b}.raw')
    print(f"pair {a}+{b}: bits={len(bits)} bytes={nfull} leftover bits={''.join(map(str,bits[nfull*8:]))}")
    print("  head",bytes(s[:24])); print("  tail",bytes(s[-48:]))
    # bytes around the plane boundary (bit N)
    k=N//8; print("  around boundary byte",k,bytes(s[k-20:k+20]))
