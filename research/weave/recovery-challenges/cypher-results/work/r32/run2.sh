#!/bin/bash
# Round 32b: near-miss 1-bit negative at t=5 XCCC seed 2 (kissat404). SIGKILL cap sized to end by ~8:25 AM PST.
cd /workspace/cypher/work/r32
date > started2.txt
xargs -P 1 -L 1 bash -c 'nice -n 5 python3 wrap.py 2640 "$0" "$1" "$2" "$3" "$4" >> out.jsonl 2>>err.log' < args2.txt
echo '{"DONE":"run2"}' >> out.jsonl
