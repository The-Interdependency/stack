import numpy as np
d=np.fromfile('case.bin',dtype=np.uint8)
rev=np.unpackbits(d).reshape(-1,8)[:,::-1]
rb=np.packbits(rev,axis=1).ravel()   # bit-reversed bytes
m=rb[::-1]                           # whole-file 1-bit-order mirror
diff=np.nonzero(m!=d)[0]
print('bytes differing from full bit-mirror:',len(diff), 'of', len(d))
x=(m^d)
for p in range(8): print('plane',p,'mismatching bits',int(((x>>p)&1).sum()))
