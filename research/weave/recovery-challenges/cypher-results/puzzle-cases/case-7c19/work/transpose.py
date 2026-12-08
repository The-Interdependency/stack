import numpy as np
d=np.fromfile('case.bin',dtype=np.uint8)
n=len(d)//8*8
w=d[:n].reshape(-1,8)
bits=np.unpackbits(w,axis=1,bitorder='little').reshape(-1,8,8)  # [blk, byte i, bit j]
for name,tb in (("T",bits.transpose(0,2,1)),("T_rev",bits.transpose(0,2,1)[:,:,::-1]),("T_byterev",bits.transpose(0,2,1)[:,::-1,:]),("T_both",bits.transpose(0,2,1)[:,::-1,::-1])):
    o=np.packbits(tb.reshape(-1,64),axis=1,bitorder='little').reshape(-1)
    o.tofile(f'work/{name}.bin')
    print(name, bytes(o[:80]))
    c=np.bincount(o,minlength=256); p=c[c>0]/c.sum(); print("  H",-(p*np.log2(p)).sum())
