# Runs kport3.py under a CPU-time cap; logs start/end wall+monotonic and child CPU even if killed.
import sys, subprocess, time, json, resource
args = sys.argv[1:]
w0, m0 = time.time(), time.monotonic()
def lim(): resource.setrlimit(resource.RLIMIT_CPU, (43200, 43200))
p = subprocess.Popen(['timeout', '-s', 'KILL', '86400', 'python3', 'kport3.py', *args], preexec_fn=lim)
rc = p.wait()
ru = resource.getrusage(resource.RUSAGE_CHILDREN)
print(json.dumps({'stamp': ' '.join(args), 'rc': rc, 'start': round(w0), 'end': round(time.time()),
  'wall': round(time.time()-w0, 1), 'mono': round(time.monotonic()-m0, 1), 'child_cpu': round(ru.ru_utime+ru.ru_stime, 1)}), flush=True)
