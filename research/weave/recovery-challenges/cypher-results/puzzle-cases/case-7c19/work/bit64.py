import numpy as np
d=np.fromfile('case.bin',dtype=np.uint8)
n=len(d)//8*8
w=d[:n].reshape(-1,8)
bits=np.unpackbits(w,axis=1,bitorder='little').astype(np.float32)  # col = byte*8+bit
m=bits.mean(0)
print("means (byte rows, bit0..7):")
for i in range(8): print(i," ".join(f"{x:.2f}" for x in m[i*8:i*8+8]))
sub=bits[::4]
c=np.corrcoef(sub.T)
np.save('work/corr64.npy',c)
for i in range(64):
    o=np.argsort(-np.abs(np.nan_to_num(c[i])))
    print(f"b{i//8}.{i%8} m={m[i]:.2f} ", " ".join(f"{j//8}.{j%8}:{c[i,j]:+.2f}" for j in o[1:6]))
