#!/usr/bin/env python3
"""Rebuild case.bin from the four recovered streams + their 6 leftover bits; compare SHA-256."""
import numpy as np, hashlib
N=17745071
left={(7,0):'010100',(3,4):'001011',(1,6):'000000',(5,2):'100100'}
names={(7,0):'recovered_bible.txt',(3,4):'recovered_pip.pyz',(1,6):'recovered_video.mp4',(5,2):'recovered_image.jpg'}
out=np.zeros(N,dtype=np.uint8)
for (a,b),fn in names.items():
    s=np.frombuffer(open(fn,'rb').read(),dtype=np.uint8)
    bits=np.concatenate([np.unpackbits(s,bitorder='big'),np.array([int(c) for c in left[(a,b)]],dtype=np.uint8)])
    assert len(bits)==2*N
    out |= bits[:N]<<a
    out |= bits[N:][::-1]<<b
h=hashlib.sha256(out.tobytes()).hexdigest(); print("rebuilt sha256",h, "MATCH" if h=='b08f101a4903ab6d70e29363bab7d5a5e08b9dad20750ef3deaebcb5ce24ff3b' else "MISMATCH")
