import numpy as np
d=np.fromfile('case.bin',dtype=np.uint8)[:8_000_000].reshape(-1,8)
bits=np.unpackbits(d,axis=1,bitorder='little').astype(np.float32)  # index = byte*8+bit
m=bits.mean(0)
print("mean per bit (byte rows, bit0..7):")
print(np.round(m.reshape(8,8),2))
x=(bits-m); c=(x.T@x)/len(x); s=np.sqrt(np.diag(c)); r=c/np.outer(s,s)
np.save('work/r64.npy',r)
for i in range(64):
  j=np.argsort(-np.abs(r[i]))[1:5]
  print(f"B{i//8}b{i%8}", ' '.join(f"B{k//8}b{k%8}:{r[i,k]:+.2f}" for k in j))
