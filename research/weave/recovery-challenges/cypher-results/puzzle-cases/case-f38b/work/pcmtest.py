import numpy as np
raw=np.fromfile('case.bin',dtype=np.uint8)[400000:400000+800000]
def smooth(x):
    x=x.astype(np.float64); x-=x.mean()
    return 1-np.mean(np.diff(x)**2)/(2*np.var(x))  # lag-1 autocorr
for dt in ['<i2','>i2','<u2','>u2','<i4','>i4','u1','i1','<f4','<i8']:
    a=np.frombuffer(raw.tobytes(),dtype=dt)
    for ch in [1,2,4,8]:
        if ch*a.itemsize>8 and ch>1: continue
        rs=[smooth(a[c::ch][:len(a)//ch]) if dt!='<f4' else np.nan for c in range(ch)]
        print(dt,ch,np.round(rs,3))
