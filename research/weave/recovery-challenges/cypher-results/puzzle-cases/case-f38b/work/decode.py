#!/usr/bin/env python3
"""Decode case.bin into its four embedded streams.
Model (derived in REPORT.md):
  * 4 streams S0..S3. Stream k is assigned odd lane (7,5,3,1)[k] and even lane (0,2,4,6)[k]
    (S0=Bible text, S1=JPEG, S2=pip zipapp, S3=MP4).
  * Forward phase: bytes 0..N-1 ascending, lanes 7,5,3,1 -> one bit per stream per byte (MSB-first bitstreams).
  * Reverse phase: bytes N-1..0 descending, slots taken in lane order 0,2,4,6; slots are dealt
    round-robin (S0,S1,S2,S3) to the streams that still have bits left.
Stream lengths (bytes) are given on the command line or default to the values found by format parsing.
"""
import numpy as np, sys, hashlib
d=np.fromfile(sys.argv[1] if len(sys.argv)>1 else '../case.bin',dtype=np.uint8)
N=len(d)
L=[4436433,4436268,4436267,4436268]   # bytes per stream: Bible, JPEG, zip, MP4
assert sum(L)==N, (sum(L),N)
odd=(7,5,3,1); even=(0,2,4,6)
fwd=[((d>>odd[k])&1).astype(np.uint8) for k in range(4)]
need=[8*L[k]-N for k in range(4)]     # bits remaining for reverse phase
# vectorised for the bulk: while all 4 streams active, stream k gets lane even[k] of bytes N-1 down
m=min(need)                            # number of bytes (from the top) where all 4 are active
rev=[((d[::-1][:m]>>even[k])&1).astype(np.uint8) for k in range(4)]
rest=[[] for _ in range(4)]
left=[need[k]-m for k in range(4)]
k=0
for i in range(N-1-m,-1,-1):
    for lane in even:
        act=[s for s in range(4) if left[s]>0]
        if not act: break
        while left[k]<=0: k=(k+1)%4
        rest[k].append((int(d[i])>>lane)&1); left[k]-=1
        k=(k+1)%4
assert all(x==0 for x in left)
names=['recovered_stream0_bible.txt','recovered_stream1_image.jpg','recovered_stream2_pip.pyz','recovered_stream3_video.mp4']
for s in range(4):
    bits=np.concatenate([fwd[s],rev[s],np.array(rest[s],dtype=np.uint8)])
    assert len(bits)==8*L[s]
    out=np.packbits(bits).tobytes()
    open(names[s],'wb').write(out)
    print(names[s],len(out),hashlib.sha256(out).hexdigest())
