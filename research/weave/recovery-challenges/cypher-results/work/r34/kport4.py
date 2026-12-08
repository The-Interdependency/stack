# Round 32 (Dec 7): kport3.py + (a) prints a 'first_model' row as soon as the first solve returns, with
# rec_eq_planted, so a recovery is recorded even if the uniqueness solve is cut off; (b) for kissat
# (no incremental add_clause) the uniqueness check rebuilds a FRESH solver with the blocking clause.
import sys, time, json, random, resource
sys.path[:0] = ['/workspace/cypher/work/r13', '/workspace/cypher/work/r12', '/workspace/cypher/work/r10']
import wln_sat as S, wln_coupled as W
from test_multi_synth import plant
from pysat.solvers import Solver
mode, t, seed, sched, sname = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), tuple(sys.argv[4]), sys.argv[5]
msg, wl, p = plant(sched, t, seed)
bits = [(b >> (7-k)) & 1 for b in msg for k in range(8)]
if mode == 'rand':
    rng = random.Random(2000+seed); wl = [[rng.randrange(2) for _ in l] for l in wl]
elif mode.startswith('near'):
    K = int(mode[4:]); rng = random.Random(3000+seed); wl = [list(l) for l in wl]
    pos = [(i, j) for i, l in enumerate(wl) for j in range(len(l))]
    for i, j in rng.sample(pos, K): wl[i][j] ^= 1
w0, m0 = time.time(), time.monotonic()
e, x, hexv = S.build(sched, 1, t, 0, 3, wl)
cl = list(e.cl)
def cpu():
    ru = resource.getrusage(resource.RUSAGE_SELF); return round(ru.ru_utime+ru.ru_stime, 1)
def row(**k):
    print(json.dumps({'mode': mode, 't': t, 'seed': seed, 'sched': ''.join(sched), 'solver': sname, 'clauses': len(cl), **k,
      'wall': round(time.time()-w0, 1), 'mono': round(time.monotonic()-m0, 1), 'cpu': cpu()}), flush=True)
sv = Solver(name=sname, bootstrap_with=cl)
r = sv.solve(); ok = None
if not r:
    row(status='none', rec_eq_planted=None); sys.exit()
m = set(l for l in sv.get_model() if l > 0)
rb = [1 if v in m else 0 for v in x]
rec = bytes(sum(rb[8*i+k] << (7-k) for k in range(8)) for i in range(len(rb)//8))
ok = (rec == msg)
open(f'rec_{mode}_t{t}_s{seed}_{sname}.bin', 'wb').write(rec)
row(stage='first_model', status='sat', rec_eq_planted=ok)
block = [-v if v in m else v for v in hexv]
if sname.startswith('kissat'):
    sv.delete(); sv = Solver(name=sname, bootstrap_with=cl + [block])
else:
    sv.add_clause(block)
row(stage='final', status='ambiguous' if sv.solve() else 'unique', rec_eq_planted=ok)
