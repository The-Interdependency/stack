# Lane j byte n = bit j of input bytes 8n..8n+7, input byte 8n is the MSB.
import numpy as np, hashlib
d=np.fromfile('case.bin',dtype=np.uint8)
n=len(d)//8
w=d[:n*8].reshape(n,8)
for j in range(8):
    bits=(w>>j)&1                      # [n,8]
    lane=np.packbits(bits,axis=1,bitorder='big').reshape(-1)
    lane.tofile(f'work/lane{j}.bin')
    print(j, hashlib.sha256(lane.tobytes()).hexdigest()[:16], bytes(lane[:48]))
tail=d[n*8:]
print("tail offset",n*8,"bytes",bytes(tail).hex())
for j in range(8):
    print(" tail lane",j,"bits(MSB-first,7 of 8):","".join(str((t>>j)&1) for t in tail))
