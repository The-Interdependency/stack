import numpy as np
for j in (0,4,2,6):
    l=np.fromfile(f'work/lane{j}.bin',dtype=np.uint8)
    b=np.unpackbits(l)
    for order in ('big','little'):
      for s in range(8):
        x=np.packbits(b[s:s+(len(b)-8)//8*8],bitorder=order)
        pr=np.mean((x>=32)&(x<127)|(x==10)|(x==13))
        c=np.bincount(x,minlength=256);p=c[c>0]/c.sum()
        if pr>0.5 or s==0: print(j,order,s,"printable=%.3f H=%.3f"%(pr,-(p*np.log2(p)).sum()),bytes(x[100:160]))
