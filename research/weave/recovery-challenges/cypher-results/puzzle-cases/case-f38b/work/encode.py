#!/usr/bin/env python3
"""Inverse of decode.py: rebuild case.bin from the 4 recovered streams; prints SHA-256."""
import numpy as np, hashlib
names=['recovered_stream0_bible.txt','recovered_stream1_image.jpg','recovered_stream2_pip.pyz','recovered_stream3_video.mp4']
S=[np.unpackbits(np.fromfile(n,dtype=np.uint8)) for n in names]
N=sum(len(s) for s in S)//8
out=np.zeros(N,dtype=np.uint8)
odd=(7,5,3,1); even=(0,2,4,6)
for k in range(4): out|=(S[k][:N].astype(np.uint8)<<odd[k])
ptr=[N]*4; left=[len(S[k])-N for k in range(4)]; k=0
m=min(left)
for s in range(4):   # bulk: all active
    out[::-1][:m] |= (S[s][N:N+m].astype(np.uint8)<<even[s]); ptr[s]+=m; left[s]-=m
for i in range(N-1-m,-1,-1):
    for lane in even:
        if not any(l>0 for l in left): break
        while left[k]<=0: k=(k+1)%4
        out[i] |= int(S[k][ptr[k]])<<lane; ptr[k]+=1; left[k]-=1; k=(k+1)%4
print(len(out), hashlib.sha256(out.tobytes()).hexdigest())
