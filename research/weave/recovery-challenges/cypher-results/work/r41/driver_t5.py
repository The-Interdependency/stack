import subprocess, sys, json, time, os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

scheds = ['JWIXCJWIXC', 'JWXICJWXIC']
t = 5
cap = 300
workers = 3
out_path = Path('/workspace/cypher/work/r41/real_t5.jsonl')
stamp_path = Path('/workspace/cypher/work/r41/stamps.jsonl')

files = [
    '08aee6dba4897588.bin', '1623779c6588e88a.bin', '20d05a2d6b9b4d83.bin',
    '2adcc98813c0ea71.bin', '2aebc28020a2f349.bin', '61fce8a501bb39ff.bin',
    '62dd5b5e0bd9e046.bin', '82f63a40488f408d.bin', '8b4ca60cc3abe436.bin',
    'a1f4c21288e518f1.bin', 'a39a328aef1db920.bin', 'ac1802b113f5df3a.bin',
    'f0ae5d4fc1034068.bin', 'f8c51bc6a5d8d866.bin'
]

# Test ar=5,7 first (faster in r40), then ar=3
jobs = [(fn, sched, t, rot, ar) for sched in scheds for ar in (5, 7, 3) for fn in files for rot in range(7)]
print(f"Starting {len(jobs)} jobs (scheds={scheds}, t={t}, cap={cap}s, workers={workers})", flush=True)

def run_one(job):
    fn, sched, t, rot, ar = job
    ep0 = time.time()
    m0 = time.monotonic()
    cmd = ['timeout', '--foreground', '-s', 'KILL', str(cap),
           'python3', '/workspace/cypher/work/r41/worker_t5.py', fn, sched, str(t), str(rot), str(ar)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    dt = round(time.monotonic() - m0, 2)
    ep1 = time.time()
    stamp = json.dumps({'file': fn, 'sched': sched, 't': t, 'rot': rot, 'ar': ar,
                        'start': round(ep0, 2), 'end': round(ep1, 2), 'mono_s': dt, 'rc': p.returncode})
    lines = [l for l in p.stdout.splitlines() if l.strip()]
    if p.returncode != 0:
        lines.append(json.dumps({'file': fn, 'sched': sched, 't': t, 'rot': rot, 'ar': ar,
                                 'status': f'rc{p.returncode}', 'wall_s': dt, 'err': p.stderr.strip()[:200]}))
    return lines, stamp

done = 0
hits = 0
timeouts = 0
t_start = time.monotonic()
with ThreadPoolExecutor(max_workers=workers) as ex, out_path.open('a') as f, stamp_path.open('a') as sf:
    futs = [ex.submit(run_one, j) for j in jobs]
    for fut in as_completed(futs):
        lines, stamp = fut.result()
        sf.write(stamp + '\n'); sf.flush()
        for line in lines:
            f.write(line + '\n'); f.flush()
            rec = json.loads(line)
            st = rec.get('status')
            if st in ('first_model', 'unique', 'ambiguous'):
                hits += 1
                print(f"*** HIT [{done+1}/{len(jobs)}]: {rec['file']} {rec['sched']} rot={rec['rot']} ar={rec['ar']} status={st} fwd={rec.get('fwd_wire_exact')}", flush=True)
            elif st and st.startswith('rc'):
                timeouts += 1
        done += 1
        if done % 28 == 0 or done == len(jobs):
            el = round(time.monotonic() - t_start, 1)
            print(f"Progress: {done}/{len(jobs)} done, {hits} hit-rows, {timeouts} timeouts/err, elapsed={el}s", flush=True)
