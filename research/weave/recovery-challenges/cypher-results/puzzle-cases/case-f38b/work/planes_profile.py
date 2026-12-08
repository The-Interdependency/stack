import numpy as np
d=np.fromfile('case.bin',dtype=np.uint8)
W=1<<18
print('offset   ' + ' '.join(f'b{p}  ' for p in range(8)))
for i in range(0,len(d),W):
    x=d[i:i+W]
    print(f'{i:9d}', ' '.join(f'{((x>>p)&1).mean():.2f}' for p in range(8)))
