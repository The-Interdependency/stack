#!/bin/bash
# Round 27 (Nov 30 daily): retry planted pos (recovery + uniqueness) at t=5 seed 3 with cadical195.
# r26 pos was SIGKILLed by the 14400 s wall cap, which box pauses ate into. Now: CPU-time cap (ulimit -t 43200)
# so pauses don't count, a loose 86400 s wall KILL backstop, and a wrapper recording child CPU even on kill.
# One job only: the box had ~2 GB RAM available at launch.
cd /workspace/cypher/work/r27
date > started.txt
nice -n 5 python3 wrap.py pos 5 3 XCCC cadical195 >> out.jsonl 2>>err.log
echo '{"DONE":1}' >> out.jsonl
