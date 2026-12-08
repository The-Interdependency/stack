import numpy as np, sys, zlib
d=np.fromfile("case.bin",dtype=np.uint8); d=d[:len(d)//8*8]
bits=np.unpackbits(d[:,None],axis=1,bitorder='little').reshape(-1,64)  # frame of 8 bytes, idx=byte*8+bit
def sel(mask):
    return [k for k in range(64) if (k%8) in mask]
groups={'s0347':sel({0,3,4,7}),'r1256':sel({1,2,5,6}),'r26':sel({2,6}),'r15':sel({1,5})}
for name,idx in groups.items():
    b=bits[:,idx].reshape(-1)
    for order in ['big','little']:
        for rev in [False,True]:
            bb=b[::-1] if rev else b
            s=np.packbits(bb,bitorder=order).tobytes()
            open(f'work/x_{name}_{order}_{"rev" if rev else "fwd"}.bin','wb').write(s)
            print(name,order,rev,s[:24].hex(), round(len(zlib.compress(s[:2000000],6))/2000000,3))
