#!/bin/bash
# Round 35 (Dec 14 daily): r34 recovered planted t=5 XCCC seeds 2 and 4 (first model = planted); seed 4's
# uniqueness solve was cut off by a box restart. Rerun seed 4 for uniqueness, and add second-seed planted
# negatives at t=5 (near1 seed 2, previously killed at 2640 s in r32; rand seed 2, never run). Cap 43200 s, 3 parallel.
cd /workspace/cypher/work/r35
date > started.txt
xargs -P 3 -L 1 bash -c 'nice -n 5 python3 wrap.py 43200 "$0" "$1" "$2" "$3" "$4" >> out.jsonl 2>>err.log' < args.txt
echo '{"DONE":1}' >> out.jsonl
