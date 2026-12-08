import numpy as np
d=np.fromfile('case.bin',dtype=np.uint8)[:2_000_000]
for order in ('big','little'):
    b=np.unpackbits(d,bitorder=order).astype(np.int8)*2-1
    b=b-b.mean()
    r=[(float(np.mean(b[l:]*b[:-l])),l) for l in range(1,200)]
    r.sort(key=lambda t:-abs(t[0]))
    print(order,[(l,round(v,4)) for v,l in r[:20]])
