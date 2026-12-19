"""Replay the frozen packet candidate; labels remain outside worker inputs."""
# === MODULE_BUILD ===
# id: zfae_packet_replay
#   module_name: packet_probe
#   module_kind: experiment
#   summary: Replay native packet inference with frozen historical controls and durable prefixes
#   owner: Stack research/zfae
#   public_surface: evaluate, main
#   tests: none
#   rollout: explicit named research candidate
#   rollback: retain separately named historical operators
#   auth_boundary: none
#   storage_boundary: caller-owned source and replay output paths
#   network_boundary: none
#   user_data_boundary: caller-owned native inputs
#   admin_only: false
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: packet_blind_replay
#   given: frozen source and questions with a separately recorded comparison archive
#   then: pass observed operands only to predictor workers; reject historical control drift; retain complete checkpoint prefixes and identify incomplete runs
# === END CONTRACTS ===
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from functools import reduce
from operator import and_
from pathlib import Path
import cmath
import gzip
import hashlib
import json
import math
import os
import time
import types

import packet_phase as packet
import origin_echo as source
import origin_probe as probe
import echo
from english_gonol.lexical_grid import spelling
from competition import pair


def independent_field(axes,rays):
    """Preserve the prior independent polar experiment as a named control."""
    points=list(source.joint_attention._moments(rays,13))
    parts=[(t,[v[0]]+[x-v[0] for x in v[1:]]) for t,v in points]
    totals=list(map(sum,zip(*(v for _,v in parts))))
    total=sum(totals)
    phases=[]
    for j,m in enumerate(totals):
        z=sum((v[j]/m)*cmath.rect(1,math.tau*float(t)) for t,v in parts) if m else 0j
        phases.append(z/abs(z) if abs(z)>=1e-13 else 0j)
    masks=[0]*17
    for i,axis in enumerate(axes):
        front,back=[0]*13,[0]*13
        for t,v in parts:
            q=4*((t-axis)%1)
            if q in (1,3):continue
            side=back if 1<q<3 else front
            for j,x in enumerate(v):side[j]+=x
        balance=[x-y for x,y in zip(front,back)]
        original=[balance[0]]+[x+balance[0] for x in balance[1:]]
        f=[math.sqrt(x/total)*z for x,z in zip(front,phases)]
        b=[math.sqrt(x/total)*z for x,z in zip(back,phases)]
        aligned=sum(map(abs,f))**2-sum(map(abs,b))**2
        phase=abs(sum(f))**2-abs(sum(b))**2
        for j,value in enumerate(original+[sum(original),sum(balance),aligned,phase]):
            if value>(1e-12 if j>=15 else 0):masks[j]|=1<<i
    return tuple(masks)


def evaluate(inputs):
    public=len(inputs)==3
    if public:
        a,b,query=map(spelling,inputs)
        state=echo.retain((a,b))
    else:
        state=echo.retain((pair('of','or'),pair('of','it')),
                          (pair('am','or'),pair('am','be')))
        query=pair(*inputs)
    result=packet.infer(state,query)
    def decode(status,output):
        if status!='closed':return status,None
        if public:return probe.echo_probe._resolve((output,))
        return 'closed',{pair(inputs[0],s):s for s in ('it','be')}[output]
    answers={'packet':decode(result.status,result.output)}
    q,memory=packet.grid.separate(packet.grid.centered(echo._ordered(query),state))
    episodes=tuple(echo._ordered(s.interior) for s in memory)
    controls={'phase':set(),'twist':set()};details=[]
    for episode in episodes:
        a,b=(x.interior for x in episode)
        for branch in echo._branch(a,b,q):
            if branch.reason not in ('embedded','closed'):continue
            fields=[]
            def observe(*args):
                value=independent_field(*args);fields.append(value);return value
            trace=types.FunctionType(source._trace.__code__,dict(vars(source),_field=observe),
                                     'trace',source._trace.__defaults__)
            masks=trace(a,b,q,branch.proposal,episodes,True,True)
            details.append(fields)
            for mode,index in (('phase',16),('twist',5)):
                if masks[index]:controls[mode].add(branch.proposal)
    for mode,choices in controls.items():
        answers[mode]=decode('closed',next(iter(choices))) if len(choices)==1 else (
                            'ambiguous' if choices else 'absent',None)
    branches=[dict(mask=mask,fields=[dict(mask=f.mask,margins=f.margins,
        packets=len(f.cloud.tips),dimensions=len(f.basis)+2) for f in fields])
        for mask,fields,charts in result.branches]
    return answers,branches,details


def sources():
    import sys
    selected={name:m for name,m in sys.modules.items() if m is not None and
        (name in ('packet_phase','packet_probe','echo','echo_probe','origin_echo','origin_probe','competition')
         or name.startswith(('ucns.','english_gonol.')))}
    result = {name:dict(path=str(Path(m.__file__).resolve()),
                       sha256=hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest())
            for name,m in selected.items() if getattr(m,'__file__',None)}
    result['packet_probe']=dict(path=str(Path(__file__).resolve()),
        sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('questions',type=Path)
    parser.add_argument('--previous',type=Path,required=True)
    parser.add_argument('--rows',type=Path,required=True)
    parser.add_argument('--summary',type=Path,required=True)
    parser.add_argument('--workers',type=int,default=1)
    parser.add_argument('--sample',type=int,default=0)
    args=parser.parse_args()
    if args.workers<1 or args.sample<0:parser.error('positive workers and nonnegative sample required')
    source_before=sources()
    datasets=[('public',list(probe._public_rows(args.questions.read_bytes()))),
              ('competition',list(probe._competitions()))]
    records=[(name,i,*row) for name,rows in datasets for i,row in enumerate(rows)]
    previous=[json.loads(line) for line in gzip.open(args.previous,'rt')]
    if len(records)!=len(previous):raise ValueError('previous replay scope differs')
    selected=list(range(len(records)))
    if args.sample:
        selected=sorted({i*(len(records)-1)//max(1,args.sample-1) for i in range(args.sample)})
    frozen=[records[i] for i in selected]
    counts=defaultdict(lambda:defaultdict(Counter));elapsed=time.monotonic()
    digest=hashlib.sha256();validated=0
    with args.rows.open('xb') as raw,ProcessPoolExecutor(args.workers) as pool:
        pending=[]
        def checkpoint():
            if not pending:return
            # Each checkpoint is a complete gzip member, so an interrupted
            # run retains a readable prefix rather than a missing-footer file.
            raw.write(gzip.compress(b''.join(pending),mtime=0));raw.flush();os.fsync(raw.fileno())
            pending.clear()
            state=dict(rows=validated,counts=counts,rows_sha256=digest.hexdigest(),
                       elapsed_seconds=time.monotonic()-elapsed,source=source_before)
            checkpoint_path=args.rows.with_suffix(args.rows.suffix+'.checkpoint.json')
            temporary=checkpoint_path.with_suffix('.tmp')
            temporary.write_text(json.dumps(state,indent=2)+'\n')
            temporary.replace(checkpoint_path)
        for ordinal,(record,result) in enumerate(zip(frozen,pool.map(evaluate,(r[3] for r in frozen),chunksize=8),strict=True)):
            dataset,index,group,inputs,gold=record
            answers,branches,fields=result
            prior=previous[selected[ordinal]]
            if prior[:4]!=[dataset,index,list(inputs),gold]:raise ValueError('previous input mismatch')
            for mode in ('phase','twist'):
                if list(answers[mode])!=prior[4][mode]:raise ValueError(f'{mode} control drift at {dataset}:{index}')
            if len(fields)!=len(prior[5]):raise ValueError('proposal branch count drift')
            for current,old in zip(fields,prior[5],strict=True):
                if [list(x) for x in current]!=old['fields']:raise ValueError(f'control field drift at {dataset}:{index}')
            validated+=1
            for mode,answer in answers.items():counts[dataset][mode][probe._score(answer,gold)]+=1
            line=(json.dumps([dataset,index,inputs,gold,answers,branches],separators=(',',':'))+'\n').encode()
            pending.append(line);digest.update(line)
            if validated%500==0:checkpoint()
            if ordinal%500==0:print(dataset,index,validated,flush=True)
        checkpoint()
    if source_before!=sources():raise ValueError('source changed during replay')
    summary=dict(rows=validated,sample=bool(args.sample),counts=counts,
        prior_controls='every phase/twist output and all17 field masks matched',
        elapsed_seconds=time.monotonic()-elapsed,rows_sha256=digest.hexdigest(),
        questions_sha256=hashlib.sha256(args.questions.read_bytes()).hexdigest(),
        previous_sha256=hashlib.sha256(args.previous.read_bytes()).hexdigest(),source=source_before)
    args.summary.write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='source'},indent=2))


if __name__=='__main__':main()
