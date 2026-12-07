# Forward re-encode check for planted recoveries: re-run the public forward code on the recovered bytes with the
# planted params and compare the wire lanes to the planted wire, and the raw wire bytes bit-for-bit.
import sys, json, glob
sys.path[:0] = ['/workspace/cypher/work/r13', '/workspace/cypher/work/r12', '/workspace/cypher/work/r10']
import wln_coupled as W
from test_multi_synth import plant
for f in sorted(glob.glob('rec_pos_t*_s*_*.bin')):
    _, tt, ss, sn = f[:-4].split('_')[1:]; t, seed = int(tt[1:]), int(ss[1:])
    sched = tuple('XCCC'); msg, wl, p = plant(sched, t, seed)
    rec = open(f, 'rb').read()
    wire_rec = W.tc.run(rec, list(sched), p); wire_pl = W.tc.run(msg, list(sched), p)
    lanes = [list(l) for l in W.tc.decode_lanes(wire_rec).lanes]
    print(json.dumps({'file': f, 'lanes_eq_planted_wire': lanes == wl, 'wire_bytes_bitexact': bytes(wire_rec) == bytes(wire_pl) if isinstance(wire_rec,(bytes,bytearray)) else wire_rec == wire_pl,
                      'rec_eq_planted_msg': rec == msg, 'tier': 'planted: forward re-encode bit-for-bit + equals planted message (not a real recovery)'}))
