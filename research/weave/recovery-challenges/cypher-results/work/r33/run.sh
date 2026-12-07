#!/bin/bash
# Round 33 (Dec 7 daily): r32 planted pos seeds 2 and 4 (kissat404) were SIGKILLed at 2820 s while sharing
# the box with 3 other jobs. Retry them one at a time (RAM ~3 GB free), SIGKILL cap 7200 s each.
cd /workspace/cypher/work/r33
date > started.txt
xargs -P 1 -L 1 bash -c 'nice -n 5 python3 wrap.py 7200 "$0" "$1" "$2" "$3" "$4" >> out.jsonl 2>>err.log' < args.txt
echo '{"DONE":1}' >> out.jsonl
