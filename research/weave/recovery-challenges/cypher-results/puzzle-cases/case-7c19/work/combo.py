# Build a stream from a chosen ordered list of bit positions taken from each input byte (MSB-first packing)
import numpy as np, sys, itertools
d=np.fromfile('case.bin',dtype=np.uint8)
def stream(bitlist, nbytes=None):
    k=len(bitlist)
    b=np.stack([(d>>j)&1 for j in bitlist],axis=1).reshape(-1)
    b=b[:len(b)//8*8]
    return np.packbits(b,bitorder='big')
for pair in ([0,4],[4,0],[2,6],[6,2],[0,4,2,6]):
    s=stream(pair)
    c=np.bincount(s,minlength=256);p=c[c>0]/c.sum()
    print(pair,"H=%.3f"%-(p*np.log2(p)).sum(),bytes(s[:60]))
