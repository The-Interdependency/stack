import numpy as np, zlib, sys
d=np.fromfile('case.bin',dtype=np.uint8)
bits=np.unpackbits(d[:,None],axis=1)  # col0=MSB(bit7)
B={7-c:bits[:,c].astype(np.int8) for c in range(8)}
print("bit-plane pair agreement (fraction equal), first 4M bytes")
n=4_000_000
for a in range(8):
  print(a,' '.join(f"{(B[a][:n]==B[b][:n]).mean():.3f}" for b in range(8)))
for lane in range(4):
  for b in range(8):
    s=np.packbits(B[b][lane::4][:800000]).tobytes()
    print('lane',lane,'bit',b,'zlib ratio',round(len(zlib.compress(s,9))/len(s),3), s[:12].hex())
