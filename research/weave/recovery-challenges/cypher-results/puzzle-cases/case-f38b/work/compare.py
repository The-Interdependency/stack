#!/usr/bin/env python3
"""Compare decoded streams with public references in ref/ (fetch with fetch_refs.sh)."""
import zipfile, subprocess
A=open('recovered_stream0_bible.txt','rb').read()
R=open('ref/pg10.txt','rb').read()
s=R.find(b'*** START'); s=R.find(b'\r\n',s)+2; e=R.find(b'*** END')
open('ref_body.txt','wb').write(R[s:e])
open('A_body.txt','wb').write(A[A.find(b'\r\n')+2:A.find(b'*** END')])
print(subprocess.run(['diff','ref_body.txt','A_body.txt'],capture_output=True,text=True).stdout)
a=zipfile.ZipFile('recovered_stream2_pip.pyz'); b=zipfile.ZipFile('ref/pip-26.2.2.pyz')
same=set(a.namelist())==set(b.namelist())
diff=[n for n in a.namelist() if a.read(n)!=b.read(n)]
print('pip: same member names:',same,'| members with different content:',diff)
