#!/usr/bin/env python3
"""Integrity / external-reference checks on recovered payloads. Run decode.py first.
Refs (public): curl -LO https://bootstrap.pypa.io/pip/zipapp/pip-26.2.2.pyz ; curl -L -o pg10.txt https://www.gutenberg.org/cache/epub/10/pg10.txt  (into work/ref/)"""
import zipfile, struct, os
z=zipfile.ZipFile('recovered_pip.pyz'); print("zip entries",len(z.infolist()),"testzip (CRC32 of every member):", z.testzip() or "ALL OK")
raw=open('recovered_pip.pyz','rb').read(); e=raw.rfind(b'PK\x05\x06')
print("EOCD at",e,"ends at",e+22,"file len",len(raw),"cd_off",struct.unpack('<I',raw[e+16:e+20])[0],"comment_len",struct.unpack('<H',raw[e+20:e+22])[0])
if os.path.exists('ref/pip-26.2.2.pyz'):
    r=zipfile.ZipFile('ref/pip-26.2.2.pyz'); A={i.filename:z.read(i) for i in z.infolist()}; B={i.filename:r.read(i) for i in r.infolist()}
    print("same member names:",set(A)==set(B),"| members differing from official pip-26.2.2.pyz:",[f for f in A if A[f]!=B.get(f)])
t=open('recovered_bible.txt','rb').read()
if os.path.exists('ref/pg10.txt'):
    g=open('ref/pg10.txt','rb').read()
    ob=t[t.find(b'***\r\n')+5:t.find(b'*** END')]; gb=g[g.find(b'***\r\n',g.find(b'*** START'))+5:g.find(b'*** END')]
    print("Bible body == current pg10 body after removing the 2 extra CRLF before END marker:", ob==gb[:-4] and gb[-4:]==b'\r\n\r\n' and gb[:-4].endswith(ob[-20:]) )
print("Bible ends with:",t[-12:])
j=open('recovered_image.jpg','rb').read(); print("JPEG ends with",j[-3:].hex(),"(EOI ffd9 present:",j.endswith(b'\xff\xd9'),")")
m=open('recovered_video.mp4','rb').read(); fs=struct.unpack('>I',m[4433242:4433246])[0]; print("MP4 last box at 4433242 type",m[4433246:4433250],"declared size",fs,"-> would end at",4433242+fs,"vs present",len(m), "nonzero bytes in free payload:",sum(1 for x in m[4433250:] if x))
