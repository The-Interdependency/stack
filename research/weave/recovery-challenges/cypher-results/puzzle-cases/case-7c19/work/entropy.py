import numpy as np, sys
d=np.fromfile('case.bin',dtype=np.uint8)
W=int(sys.argv[1]) if len(sys.argv)>1 else 65536
for i in range(0,len(d),W):
    c=np.bincount(d[i:i+W],minlength=256); p=c[c>0]/c.sum()
    e=-(p*np.log2(p)).sum()
    print(f"{i:10d} {e:.3f} hi={np.mean(d[i:i+W]>=0x80):.3f} uniq={np.count_nonzero(c)}")
