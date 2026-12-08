import numpy as np
d=np.fromfile('case.bin',dtype=np.uint8)
def analyze(s,e):
    w=d[s:e].reshape(-1,8)
    b=np.unpackbits(w,axis=1,bitorder='little').astype(np.float32)
    m=b.mean(0)
    lag=[np.corrcoef(b[:-1,k],b[1:,k])[0,1] if 0<m[k]<1 else np.nan for k in range(64)]
    print(f"--- region {s}-{e}")
    for i in range(8): print(i," ".join(f"{m[i*8+j]:.2f}/{lag[i*8+j]:+.2f}" for j in range(8)))
    c=np.nan_to_num(np.corrcoef(b.T))
    for k in range(64):
        o=np.argsort(-np.abs(c[k]))[1:5]
        if abs(c[k,o[0]])>0.5: print(f"  {k//8}.{k%8}:", " ".join(f"{j//8}.{j%8}{c[k,j]:+.2f}" for j in o))
analyze(0,16384); analyze(32768,65536)
