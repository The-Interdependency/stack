import numpy as np
d=np.fromfile('case.bin',dtype=np.uint8)
def nib(x,bits):
    v=np.zeros_like(x)
    for i,b in enumerate(bits): v|=((x>>b)&1)<<i
    return v
A=nib(d,[0,3,4,7]); B=nib(d,[1,2,5,6])
for name,v in (("A(0x99)",A),("B(0x66)",B)):
    c=np.bincount(v,minlength=16); p=c/c.sum(); print(name,"H=",-(p*np.log2(p)).sum(), np.round(p,4))
    # pair entropy
    pr=v[:-1].astype(int)*16+v[1:]; c=np.bincount(pr,minlength=256);p=c[c>0]/c.sum();print("  pairH",-(p*np.log2(p)).sum())
    for k in (8,): 
        for j in range(8):
            s=v[j::8];c=np.bincount(s,minlength=16);p=c[c>0]/c.sum();print(f"   pos{j} H={-(p*np.log2(p)).sum():.4f}")
# B to bytes
Bb=(B[0::2]|(B[1::2]<<4)).astype(np.uint8); Bb.tofile('work/B_lo_hi.bin')
Bc=((B[0::2]<<4)|B[1::2]).astype(np.uint8); Bc.tofile('work/B_hi_lo.bin')
print(bytes(Bb[:64]).hex()); print(bytes(Bc[:64]).hex())
