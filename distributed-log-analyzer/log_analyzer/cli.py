import argparse,json,time
from .generator import generate_log
from .modes import run_sequential,run_multiprocessing
from .master import Master
from .worker import Worker
from .benchmark import speedup,efficiency,karp_flatt
def main():
 p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True)
 g=sub.add_parser('generate');g.add_argument('--output',required=True);g.add_argument('--lines',type=int,default=1000)
 a=sub.add_parser('analyze');a.add_argument('path');a.add_argument('--mode',choices=['sequential','multiprocessing'],default='sequential');a.add_argument('--workers',type=int,default=2)
 m=sub.add_parser('master');m.add_argument('path');m.add_argument('--port',type=int,default=9000);m.add_argument('--scheduler',choices=['static','dynamic','work-stealing'],default='dynamic')
 w=sub.add_parser('worker');w.add_argument('--host',required=True);w.add_argument('--port',type=int,default=9000);w.add_argument('--name',required=True)
 b=sub.add_parser('benchmark');b.add_argument('path');b.add_argument('--workers',default='1,2,4,8')
 x=p.parse_args()
 if x.cmd=='generate': generate_log(x.output,x.lines)
 elif x.cmd=='analyze': print(json.dumps((run_multiprocessing(x.path,x.workers) if x.mode=='multiprocessing' else run_sequential(x.path)).to_dict(),indent=2))
 elif x.cmd=='worker': Worker(x.host,x.port,x.name).run()
 elif x.cmd=='master':
  m=Master(x.path,x.scheduler).start(port=x.port); print(f'Master listening on {m.port}')
  try:
   while not m.wait_for_completion(.5): pass
   print(json.dumps(m.final_report().to_dict(),indent=2))
  finally: m.stop()
 else:
  started=time.perf_counter(); run_sequential(x.path); baseline=time.perf_counter()-started; rows=[]
  for n in map(int,x.workers.split(',')):
   started=time.perf_counter();run_multiprocessing(x.path,n); elapsed=time.perf_counter()-started; s=speedup(baseline,elapsed); rows.append({'workers':n,'seconds':elapsed,'speedup':s,'efficiency':efficiency(s,n),'karp_flatt':karp_flatt(s,n) if n>1 else 0})
  print(json.dumps(rows,indent=2))
