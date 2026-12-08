# Rebuild 4 carrier files: carrier = bitplane(hi) forward ++ bitplane(lo) reversed (MSB-first packing)
import numpy as np, hashlib
d=np.fromfile('case.bin',dtype=np.uint8)
pairs={'A_p7_p0':(7,0),'B_p3_p4':(3,4),'C_p1_p6':(1,6),'D_p5_p2':(5,2)}
for name,(hi,lo) in pairs.items():
    bh=((d>>hi)&1).astype(np.uint8)
    bl=((d>>lo)&1).astype(np.uint8)[::-1]
    out=np.packbits(np.concatenate([bh,bl])).tobytes()
    fn=f'work/carrier_{name}.bin'; open(fn,'wb').write(out)
    print(fn,len(out),hashlib.sha256(out).hexdigest())
