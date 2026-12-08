import struct
b=open('recovered_video.mp4','rb').read()
def walk(s,e,dep=0):
    i=s
    while i+8<=e:
        sz,typ=struct.unpack('>I4s',b[i:i+8]); hdr=8
        if sz==1: sz=struct.unpack('>Q',b[i+8:i+16])[0]; hdr=16
        if sz==0: sz=e-i
        print("  "*dep+f"{i:9d} {typ.decode('latin1')} size={sz}")
        if sz<8: print("  bad size; stop"); return i
        if typ in (b'moov',b'trak',b'mdia',b'minf',b'stbl',b'udta',b'edts',b'dinf') and dep<6: walk(i+hdr,i+sz,dep+1)
        if typ==b'meta': walk(i+hdr+4,i+sz,dep+1)
        i+=sz
    return i
end=walk(0,len(b))
print("top-level end",end,"len",len(b))
nz=len(b.rstrip(b'\x00')); print("last nonzero byte at",nz-1)
