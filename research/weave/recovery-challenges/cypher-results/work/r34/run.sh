#!/bin/bash
# Round 34 (Dec 8 daily): r33 planted pos t=5 XCCC kissat404 seeds 2 and 4 each hit the 7200 s SIGKILL
# cap unsolved (seed 3 solved in 349 s CPU in r25). Retry both with a 43200 s (12 h) cap, 2 in parallel
# (8 cores, ~12 GB available), to learn whether these planted instances are reachable at all.
cd /workspace/cypher/work/r34
date > started.txt
xargs -P 2 -L 1 bash -c 'nice -n 5 python3 wrap.py 43200 "$0" "$1" "$2" "$3" "$4" >> out.jsonl 2>>err.log' < args.txt
echo '{"DONE":1}' >> out.jsonl
