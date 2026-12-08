import numpy as np
d=np.fromfile('case.bin',dtype=np.uint8)
print("len",len(d), "mod8",len(d)%8)
def nib(x,bits):
    v=np.zeros_like(x)
    for i,b in enumerate(bits): v|=((x>>b)&1)<<i
    return v
for nm,bits in (("A",[0,3,4,7]),("B",[1,2,5,6])):
    v=nib(d,bits); n=len(v)//2*2
    lo=(v[0:n:2]|(v[1:n:2]<<4)).astype(np.uint8); hi=((v[0:n:2]<<4)|v[1:n:2]).astype(np.uint8)
    lo.tofile(f'work/{nm}_lohi.bin'); hi.tofile(f'work/{nm}_hilo.bin')
    print(nm,"lohi",bytes(lo[:48]).hex()); print(nm,"hilo",bytes(hi[:48]).hex())
