import numpy as np
d=np.fromfile('case.bin',dtype=np.uint8)[:4_000_000]
res=[]
for lag in range(1,8193):
    res.append((np.mean(d[lag:]==d[:-lag]),lag))
res.sort(reverse=True)
print("baseline expect ~", sum((np.bincount(d,minlength=256)/len(d))**2))
for r,l in res[:30]: print(l, round(r,5))
