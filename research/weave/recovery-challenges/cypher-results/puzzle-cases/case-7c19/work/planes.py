import numpy as np,sys
d=np.fromfile('case.bin',dtype=np.uint8)
W=int(sys.argv[1]); lim=int(sys.argv[2])
prev=None
for i in range(0,lim,W):
    s=d[i:i+W]
    row=[]
    for b in range(8):
        x=((s>>b)&1).astype(float)
        row.append(f"{x.mean():.2f}")
    line=" ".join(row)
    print(f"{i:9d} {line}")
