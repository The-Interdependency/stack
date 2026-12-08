import numpy as np
d=np.fromfile('case.bin',dtype=np.uint8)[400000:400000+8*500000].reshape(-1,8)
bits=np.unpackbits(d,axis=1,bitorder='little').astype(np.float32)
x=bits-bits.mean(0); s=x.std(0)+1e-9
for lag in [1,2,3,4]:
    r=(x[:-lag]*x[lag:]).mean(0)/(s*s)
    print('lag',lag); print(np.round(r.reshape(8,8),2))
