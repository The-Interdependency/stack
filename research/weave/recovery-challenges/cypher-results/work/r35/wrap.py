# r35 wrapper (copied unchanged from r34). # r34 wrapper (copied unchanged from r33): r33 wrapper (copy of r32 wrap.py; adds timeout --foreground so a SIGKILLed child is still reaped and its CPU counted -- r32 killed rows logged child_cpu 0.0): runs kport4.py under timeout -s KILL CAP; appends start/end wall, monotonic, child CPU
# to stamps.jsonl even when the child is killed. Usage: wrap.py CAP mode t seed sched solver
import sys, subprocess, time, json, resource
cap, args = sys.argv[1], sys.argv[2:]
w0, m0 = time.time(), time.monotonic()
open('stamps.jsonl','a').write(json.dumps({'stamp':' '.join(args),'event':'start','start':round(w0)})+'\n')
p = subprocess.Popen(['timeout', '--foreground', '-s', 'KILL', cap, 'python3', 'kport4.py', *args])
open('pids.txt','a').write(f'{p.pid} {" ".join(args)}\n')
rc = p.wait()
ru = resource.getrusage(resource.RUSAGE_CHILDREN)
open('stamps.jsonl','a').write(json.dumps({'stamp': ' '.join(args), 'event':'end', 'rc': rc, 'cap': int(cap), 'start': round(w0), 'end': round(time.time()),
  'wall': round(time.time()-w0, 1), 'mono': round(time.monotonic()-m0, 1), 'child_cpu': round(ru.ru_utime+ru.ru_stime, 1)})+'\n')
