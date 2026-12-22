import subprocess, sys, json, time, os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

scheds = sys.argv[1].split(',')
t = int(sys.argv[2])
cap = int(sys.argv[3])
workers = int(sys.argv[4])
out_path = Path(sys.argv[5])

files = [
    '04be9cd9a7bbecac.bin', '05ae019faa3e99bf.bin', '2535d6a67bd54353.bin',
    '36dc1c8370c80e02.bin', '53952321d61d08d3.bin', '66d11861fbf42ce4.bin',
    '838679bd89b4523e.bin', '86a7a9f4a718037f.bin', 'c05d5e9714439807.bin',
    'c7c28c18e59e48ca.bin', 'cd451d1bf6d490cd.bin', 'dc627fcc2ed9fcfd.bin'
]

jobs = [(fn, sched, t, rot, ar) for sched in scheds for fn in files for rot in range(7) for ar in (3, 5, 7)]
print(f"Starting {len(jobs)} jobs (scheds={scheds}, t={t}, cap={cap}s, workers={workers})", flush=True)

def run_one(job):
    fn, sched, t, rot, ar = job
    t0 = time.monotonic()
    cmd = ['timeout', '--foreground', '-s', 'KILL', str(cap),
           'python3', '/workspace/cypher/work/r40/worker_2c.py', fn, sched, str(t), str(rot), str(ar)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    dt = round(time.monotonic() - t0, 2)
    if p.returncode == 0 and p.stdout.strip():
        return p.stdout.strip()
    return json.dumps({'file': fn, 'sched': sched, 't': t, 'rot': rot, 'ar': ar,
                       'status': f'rc{p.returncode}', 'wall_s': dt, 'err': p.stderr.strip()[:200]})

done = 0
hits = 0
timeouts = 0
t_start = time.monotonic()
with ThreadPoolExecutor(max_workers=workers) as ex, out_path.open('a') as f:
    futs = [ex.submit(run_one, j) for j in jobs]
    for fut in as_completed(futs):
        line = fut.result()
        f.write(line + '\n'); f.flush()
        done += 1
        rec = json.loads(line)
        st = rec.get('status')
        if st in ('unique', 'ambiguous'):
            hits += 1
            print(f"*** HIT #{hits} [{done}/{len(jobs)}]: {rec['file']} {rec['sched']} rot={rec['rot']} ar={rec['ar']} status={st} fwd={rec.get('fwd_wire_exact')} solve={rec.get('solve_s')}s uniq={rec.get('uniq_s')}s", flush=True)
            print(f"    MSG: {rec.get('msg')!r}", flush=True)
        elif st.startswith('rc'):
            timeouts += 1
        if done % 42 == 0 or done == len(jobs):
            el = round(time.monotonic() - t_start, 1)
            print(f"Progress: {done}/{len(jobs)} done, {hits} hits, {timeouts} timeouts/err, elapsed={el}s", flush=True)
