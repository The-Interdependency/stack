#!/usr/bin/env python3
"""Format/self-consistency checks on the four decoded streams (run after decode.py)."""
import zipfile, struct, subprocess, hashlib, re
A=open('recovered_stream0_bible.txt','rb').read()
J=open('recovered_stream1_image.jpg','rb').read()
Z='recovered_stream2_pip.pyz'
M=open('recovered_stream3_video.mp4','rb').read()
print('[S0] starts', A[:48], '| ends', A[-48:])
print('[S0] utf-8 decodes:', bool(A.decode('utf-8')))
print('[S1] SOI', J[:2].hex(), 'EOI', J[-2:].hex(), 'EOI count', J.count(b'\xff\xd9'))
z=zipfile.ZipFile(Z); print('[S2] entries', len(z.namelist()), 'testzip (CRC32 of all members):', z.testzip())
f=open(Z,'rb').read(); e=f.rfind(b'PK\x05\x06'); print('[S2] EOCD ends exactly at EOF:', e+22==len(f))
i=0; boxes=[]
while i<len(M):
    sz,t=struct.unpack('>I4s',M[i:i+8]); boxes.append((i,sz,t.decode())); i+=sz
print('[S3] top-level boxes', boxes, 'end==len', i==len(M))
print('[S3] trailing free box all zero:', set(M[boxes[-1][0]+8:])=={0})
for fn in ['recovered_stream1_image.jpg','recovered_stream3_video.mp4']:
    r=subprocess.run(['ffmpeg','-v','error','-i',fn,'-f','null','-'],capture_output=True,text=True)
    print('[ffmpeg full decode]',fn,'errors:',repr(r.stderr.strip()) or 'none')
