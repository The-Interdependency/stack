#!/usr/bin/env python3
"""Map a payload byte range (stream offset) to case.bin byte offsets + bit plane."""
N=17745071
def loc(a,b,start,length):
    t0,t1=start*8,(start+length)*8-1
    parts=[]
    if t0<N: parts.append(f"case.bin bytes {t0}..{min(t1,N-1)} bit{a} (forward)")
    if t1>=N:
        u0,u1=max(t0,N),t1
        parts.append(f"case.bin bytes {2*N-1-u1}..{2*N-1-u0} bit{b} (read backwards)")
    return "; ".join(parts)
items=[("Bible '*** START OF THE PROJECT GUTENBERG EBOOK 10 ***'",7,0,0,47),
("Bible: plane switch mid-'65:9 Thou visitest' (stream byte 2218133)",7,0,2218125,16),
("Bible '*** END ... EBOOK 10 ***\\r' (last 46 bytes)",7,0,4436267-46,46),
("pip.pyz shebang '#!/usr/bin/env python3\\n'",3,4,0,23),
("pip.pyz first local header PK\\x03\\x04",3,4,23,4),
("pip.pyz central directory start",3,4,4400726,4),
("pip.pyz EOCD PK\\x05\\x06 (22 bytes)",3,4,4436245,22),
("MP4 ftyp box",1,6,0,32),("MP4 moov box",1,6,32,43278),("MP4 mdat box",1,6,43318,4389924),
("MP4 trailing free box (declared 3026 bytes, 3025 present)",1,6,4433242,3025),
("JPEG SOI+COM (28014-byte comment of spaces)",5,2,0,28018),
("JPEG SOF0 3550x3702",5,2,28174,19),("JPEG SOS",5,2,28625,14),
("JPEG final byte 0xFF (EOI 0xD9 missing)",5,2,4436266,1),
]
for name,a,b,s,l in items: print(f"- {name}: stream[{s}:{s+l}] -> {loc(a,b,s,l)}")
print("- 6 leftover bits per stream: stream bits 35490136..35490141 -> case.bin bytes 5..0, bit b of each pair")
print("- 7-byte tail (bytes 17745064..17745070) is not a full 8-byte unit but is fully used by all planes")
