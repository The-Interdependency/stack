import sys, time, random, json, resource
sys.path[:0] = ['/workspace/cypher/work/r15', '/workspace/cypher/work/r13', '/workspace/cypher/work/r12', '/workspace/cypher/work/r10']
import wln_sat2 as S, wln_coupled as W
from pysat.solvers import Solver

mode, sched, t, seed, ar_true = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
rng = random.Random(seed)
hx = ''.join(rng.choice('0123456789abcdef') for _ in range(32)).encode()
msg = W.TEMPLATE[:W.HEXLO] + hx + W.TEMPLATE[W.HEXHI:]
corpus = bytes(rng.randrange(256) for _ in range(256))
off = rng.randrange(512)
rot_true = 2 % t
p = dict(W.DUMMY, initial_lanes=3, thread_count=t, lane_rotation=rot_true, inter_arity=ar_true,
         corpus_hex=corpus.hex(), corpus_bit_offset=off)
wire = W.tc.run(msg, list(sched), p)
wl = [list(l) for l in W.tc.decode_lanes(wire).lanes]

rot_test = rot_true if mode == 'pos' else (rot_true + 1) % t
t0 = time.monotonic()
e, x, hexv = S.build(tuple(sched), 3, t, rot_test, ar_true, wl)
t_build = time.monotonic() - t0
t1 = time.monotonic()
with Solver(name='kissat404', bootstrap_with=e.cl) as sv:
    r = sv.solve()
    t_solve = time.monotonic() - t1
    ru = resource.getrusage(resource.RUSAGE_SELF)
    res = {'stage': 'first', 'mode': mode, 'sched': sched, 't': t, 'ar': ar_true, 'seed': seed,
           'clauses': len(e.cl), 'build_s': round(t_build, 2), 'solve_s': round(t_solve, 2),
           'cpu_s': round(ru.ru_utime + ru.ru_stime, 2), 'sat': r}
    if r:
        m = set(l for l in sv.get_model() if l > 0)
        bits = [1 if v in m else 0 for v in x]
        rec = bytes(sum(bits[8*i+k] << (7-k) for k in range(8)) for i in range(len(bits)//8))
        res['rec_eq_planted'] = (rec == msg)
        L = max(e.Wv) + 1
        wb = [1 if e.Wv.get(i) in m else 0 for i in range(L)]
        wb += [0] * (-len(wb) % 8) + [0] * 64
        c2 = bytes(sum(wb[8*i+k] << (7-k) for k in range(8)) for i in range(len(wb)//8))
        p2 = dict(W.DUMMY, initial_lanes=3, thread_count=t, lane_rotation=rot_test, inter_arity=ar_true,
                  corpus_hex=c2.hex(), corpus_bit_offset=0)
        wire2 = W.tc.run(rec, list(sched), p2)
        res['fwd_wire_exact'] = (wire2 == wire)
    print(json.dumps(res), flush=True)
    if r:
        block = [-v if v in m else v for v in hexv]
        t2 = time.monotonic()
        with Solver(name='kissat404', bootstrap_with=e.cl + [block]) as sv2:
            r2 = sv2.solve()
            res2 = {'stage': 'uniq', 'mode': mode, 'sched': sched, 't': t, 'ar': ar_true, 'seed': seed,
                    'unique': (not r2), 'uniq_s': round(time.monotonic() - t2, 2)}
            print(json.dumps(res2), flush=True)
