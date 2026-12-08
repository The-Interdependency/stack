import numpy as np
d=np.fromfile('case.bin',dtype=np.uint8)
for p in range(8):
    b=((d>>p)&1).astype(np.uint8)
    for order in ['big','little']:
        s=np.packbits(b,bitorder=order).tobytes()
        open(f'work/plane{p}_{order}.bin','wb').write(s)
