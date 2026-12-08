# Additive publish of changed files to cypher/recovery-results-20261107 via git Data API (no force).
import json, subprocess, os, hashlib, base64, sys
R='repos/The-Interdependency/stack'; BR='cypher/recovery-results-20261107'
PFX='research/weave/recovery-challenges/cypher-results/'; ROOT='/workspace/cypher'
def gh(*a, inp=None):
    out=subprocess.run(['gh','api',*a],input=inp,capture_output=True,text=True)
    if out.returncode: sys.exit(out.stderr)
    return json.loads(out.stdout) if out.stdout.strip() else None
head=gh(f'{R}/git/ref/heads/{BR}')['object']['sha']
base=gh(f'{R}/git/commits/{head}')['tree']['sha']
tree=gh(f'{R}/git/trees/{base}?recursive=1')
remote={t['path'][len(PFX):]:t['sha'] for t in tree['tree'] if t['path'].startswith(PFX) and t['type']=='blob'}
skip=('__pycache__','/pub/','r13/jobs.json')
local=['LOG.md','README.md','REPRODUCE.md','REPRODUCE_v2.md','PUBLICATION_DIARY.md']
for d in ['work/r13','work/r14','work/r15','work/r16','work/r17','work/r18','work/r19','work/r20','work/r21','work/r22','work/r23','work/r24','work/r25','work/r26','work/r27','work/r32','work/r33','work/r34','work/v2_recovered','work/r10']:
    for dp,_,fs in os.walk(os.path.join(ROOT,d)):
        local+= [os.path.relpath(os.path.join(dp,f),ROOT) for f in fs]
changed=[]
for p in sorted(set(local)):
    if any(s in p for s in skip): continue
    b=open(os.path.join(ROOT,p),'rb').read()
    if os.path.getsize(os.path.join(ROOT,p))>5_000_000: print('skip big',p); continue
    sha=hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()
    if remote.get(p)!=sha: changed.append(p)
print(len(changed),'changed'); print(changed)
if '--go' not in sys.argv: sys.exit()
entries=[]
for p in changed:
    b=open(os.path.join(ROOT,p),'rb').read()
    blob=gh(f'{R}/git/blobs','--input','-',inp=json.dumps({'content':base64.b64encode(b).decode(),'encoding':'base64'}))
    entries.append({'path':PFX+p,'mode':'100755' if os.access(os.path.join(ROOT,p),os.X_OK) and p.endswith('.sh') else '100644','type':'blob','sha':blob['sha']})
nt=gh(f'{R}/git/trees','--input','-',inp=json.dumps({'base_tree':base,'tree':entries}))
msg=sys.argv[sys.argv.index('--go')+1]
c=gh(f'{R}/git/commits','--input','-',inp=json.dumps({'message':msg,'tree':nt['sha'],'parents':[head]}))
r=gh(f'{R}/git/refs/heads/{BR}','-X','PATCH','--input','-',inp=json.dumps({'sha':c['sha'],'force':False}))
print('pushed',c['sha'],r['object']['sha'])
