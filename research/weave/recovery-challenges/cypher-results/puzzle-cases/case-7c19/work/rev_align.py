import numpy as np
d=np.fromfile('case.bin',dtype=np.uint8); N=len(d)
for j in range(8):
    r=((d>>j)&1).astype(np.uint8)[::-1]
    for s in range(8):
        x=np.packbits(r[s:s+(N-s)//8*8],bitorder='big')
        pr=np.mean(((x>=32)&(x<127))|(x==10)|(x==13))
        print(j,s,"pr=%.3f"%pr,bytes(x[:40]),bytes(x[-24:]))
