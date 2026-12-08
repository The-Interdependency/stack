import numpy as np
d=np.fromfile('case.bin',dtype=np.uint8)
for k in (2,4,8,16):
  print("period",k)
  for j in range(k):
    s=d[j::k]; c=np.bincount(s,minlength=256); p=c[c>0]/c.sum()
    print(f"  pos{j}: H={-(p*np.log2(p)).sum():.3f} mean={s.mean():.1f} bits="+"".join(f"{np.mean((s>>b)&1):.2f} " for b in range(8)))
