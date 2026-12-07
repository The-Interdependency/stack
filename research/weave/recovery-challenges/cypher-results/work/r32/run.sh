#!/bin/bash
# Round 32 (Dec 7 pre-reset window): planted pos (recovery + uniqueness) at t=5 XCCC, seeds 3,2,4, kissat404,
# fresh-solver uniqueness. 3 parallel, nice 5, SIGKILL cap 2820 s (ends by ~8:30 AM PST).
cd /workspace/cypher/work/r32
date > started.txt
xargs -P 3 -L 1 bash -c 'nice -n 5 python3 wrap.py 2820 "$0" "$1" "$2" "$3" "$4" >> out.jsonl 2>>err.log'  < args.txt
echo '{"DONE":1}' >> out.jsonl
