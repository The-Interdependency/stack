import numpy as np,sys
d=np.fromfile('case.bin',dtype=np.uint8)
def nib(x,bits):
    v=np.zeros_like(x)
    for i,b in enumerate(bits): v|=((x>>b)&1)<<i
    return v
A=nib(d,[0,3,4,7]); B=nib(d,[1,2,5,6])
W=int(sys.argv[1]); lim=int(sys.argv[2]) if len(sys.argv)>2 else len(d)
def H(v,k=16):
    c=np.bincount(v,minlength=k);p=c[c>0]/c.sum();return -(p*np.log2(p)).sum()
for i in range(0,lim,W):
    a=A[i:i+W]; b=B[i:i+W]
    mi=H(a)+H(b)-H(a.astype(int)*16+b,256)
    print(f"{i:9d} HA={H(a):.3f} HB={H(b):.3f} MI={mi:.4f} Bbits="+" ".join(f"{np.mean((b>>k)&1):.2f}" for k in range(4)))
