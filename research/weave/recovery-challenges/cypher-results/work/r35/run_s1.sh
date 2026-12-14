#!/bin/bash
# Round 35 extra job: planted pos t=5 XCCC kissat404 seed 1, unsolved at earlier 4200-7200 s caps; cap 43200 s.
cd /workspace/cypher/work/r35
nice -n 5 python3 wrap.py 43200 pos 5 1 XCCC kissat404 >> out.jsonl 2>>err.log
echo '{"DONE_s1":1}' >> out.jsonl
