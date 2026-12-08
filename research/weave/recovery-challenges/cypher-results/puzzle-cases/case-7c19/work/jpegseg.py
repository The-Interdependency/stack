import struct,sys
b=open('recovered_image.jpg','rb').read()
i=2
while i<len(b):
    assert b[i]==0xff, (i,b[i:i+4])
    m=b[i+1]
    if m==0xd9: print(i,"EOI");break
    L=struct.unpack('>H',b[i+2:i+4])[0]
    print(f"{i:8d} FF{m:02X} len={L}", b[i+4:i+4+min(L-2,40)])
    if m==0xda:
        j=i+2+L
        # scan for next marker not 00/RST
        k=j
        while True:
            k=b.find(b'\xff',k)
            if k<0: print("no EOI; scan data runs to end", len(b)); sys.exit()
            if k+1>=len(b): print('  scan data',j,'-> runs to end of stream; last byte 0xFF at',k,'(no EOI)'); sys.exit()
            if b[k+1]==0 or 0xd0<=b[k+1]<=0xd7: k+=2; continue
            print("  scan data",j,"->",k); i=k; break
        continue
    i+=2+L
