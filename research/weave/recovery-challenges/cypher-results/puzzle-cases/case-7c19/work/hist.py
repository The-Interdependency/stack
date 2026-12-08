import numpy as np
d=np.fromfile('case.bin',dtype=np.uint8)
c=np.bincount(d,minlength=256)
o=np.argsort(-c)
print("top:",[(hex(i),int(c[i])) for i in o[:24]])
print("bottom:",[(hex(i),int(c[i])) for i in o[-12:]])
# bit frequencies
for b in range(8): print("bit",b, np.mean((d>>b)&1))
