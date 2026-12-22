import sys, time, json, resource
from pathlib import Path
sys.path[:0] = ['/workspace/cypher/work/r15', '/workspace/cypher/work/r13', '/workspace/cypher/work/r12', '/workspace/cypher/work/r10']
import wln_sat2 as S, wln_coupled as W
from pysat.solvers import Solver

fn, sched, t, rot, ar = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
wire = Path('/workspace/cypher/v2/blind/files', fn).read_bytes()
wl = [list(l) for l in W.tc.decode_lanes(wire).lanes]

m0 = time.monotonic()
b = S.build(tuple(sched), 3, t, rot, ar, wl)
if b is None:
    print(json.dumps({'file': fn, 'sched': sched, 't': t, 'rot': rot, 'ar': ar, 'status': 'shape'}), flush=True)
    sys.exit(0)
e, x, hexv = b
t_build = time.monotonic() - m0

m1 = time.monotonic()
with Solver(name='kissat404', bootstrap_with=e.cl) as sv:
    r = sv.solve()
    t_solve = time.monotonic() - m1
    ru = resource.getrusage(resource.RUSAGE_SELF)
    cpu_s = round(ru.ru_utime + ru.ru_stime, 2)
    if not r:
        print(json.dumps({'file': fn, 'sched': sched, 't': t, 'rot': rot, 'ar': ar,
                          'status': 'none', 'build_s': round(t_build, 2), 'solve_s': round(t_solve, 2), 'cpu_s': cpu_s}), flush=True)
        sys.exit(0)
    m = set(l for l in sv.get_model() if l > 0)
    bits = [1 if v in m else 0 for v in x]
    msg = bytes(sum(bits[8*i+k] << (7-k) for k in range(8)) for i in range(len(bits)//8))
    L = max(e.Wv) + 1
    wb = [1 if e.Wv.get(i) in m else 0 for i in range(L)]
    wb += [0] * (-len(wb) % 8) + [0] * 64
    corpus = bytes(sum(wb[8*i+k] << (7-k) for k in range(8)) for i in range(len(wb)//8))
    p2 = dict(W.DUMMY, initial_lanes=3, thread_count=t, lane_rotation=rot, inter_arity=ar,
              corpus_hex=corpus.hex(), corpus_bit_offset=0)
    wire2 = W.tc.run(msg, list(sched), p2)
    fwd_exact = (wire2 == wire)
    hit_dir = Path('/workspace/cypher/work/r41/hits')
    hit_dir.mkdir(exist_ok=True)
    stem = f"{fn[:-4]}_{sched}_t{t}_r{rot}_a{ar}"
    (hit_dir / f"{stem}.msg").write_bytes(msg)
    (hit_dir / f"{stem}.corpus.hex").write_text(corpus.hex())
    print(json.dumps({
        'file': fn, 'sched': sched, 't': t, 'rot': rot, 'ar': ar,
        'status': 'first_model', 'fwd_wire_exact': fwd_exact, 'window_bits': L,
        'msg': msg.decode('latin1'), 'build_s': round(t_build, 2),
        'solve_s': round(t_solve, 2), 'cpu_s': cpu_s
    }), flush=True)
    block = [-v if v in m else v for v in hexv]
    m2 = time.monotonic()
    with Solver(name='kissat404', bootstrap_with=e.cl + [block]) as sv2:
        r2 = sv2.solve()
        t_uniq = time.monotonic() - m2
    ru2 = resource.getrusage(resource.RUSAGE_SELF)
    cpu_total = round(ru2.ru_utime + ru2.ru_stime, 2)
    print(json.dumps({
        'file': fn, 'sched': sched, 't': t, 'rot': rot, 'ar': ar,
        'status': 'ambiguous' if r2 else 'unique',
        'fwd_wire_exact': fwd_exact, 'window_bits': L,
        'msg': msg.decode('latin1'), 'build_s': round(t_build, 2),
        'solve_s': round(t_solve, 2), 'uniq_s': round(t_uniq, 2), 'cpu_s': cpu_total
    }), flush=True)
