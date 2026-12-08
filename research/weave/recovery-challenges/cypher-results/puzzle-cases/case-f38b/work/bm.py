import numpy as np
def bm(s):
    s=list(map(int,s)); n=len(s)
    c=[0]*n; b=[0]*n; c[0]=b[0]=1; L=0; m=-1
    for N in range(n):
        d=s[N]
        for i in range(1,L+1): d^=c[i]&s[N-i]
        if d:
            t=c[:]; 
            for i in range(N-m,n): 
                if b[i-(N-m)]: c[i]^=1
            if 2*L<=N: L=N+1-L; m=N; b=t
    return L
d=np.fromfile('case.bin',dtype=np.uint8,count=40000)
N=3000
for order in ['big','little']:
    bits=np.unpackbits(d,bitorder=order)
    print(order,'whole stream L=',bm(bits[1000*8:1000*8+N]))
    for p in range(8):
        print(' plane',p,bm(np.unpackbits(d[:,None],axis=1,bitorder='little')[2000:2000+N,p]))
    break
