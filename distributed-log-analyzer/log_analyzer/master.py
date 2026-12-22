import socket,threading,time
from .chunking import make_chunks
from .scheduler import Scheduler
from .protocol import read_message,send_message
from .models import PartialReport
from .parser import merge_reports
class Master:
 def __init__(self,path,strategy='dynamic',target_bytes=65536,heartbeat_timeout=10):
  self.path=str(path); self.scheduler=Scheduler(strategy,make_chunks(path,target_bytes)); self.heartbeat_timeout=heartbeat_timeout; self.partial_results={}; self.workers={}; self.lock=threading.RLock(); self.done=threading.Event(); self.running=False; self.port=None
 def start(self,host='127.0.0.1',port=0):
  self.sock=socket.socket(); self.sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); self.sock.bind((host,port)); self.sock.listen(); self.sock.settimeout(.2); self.port=self.sock.getsockname()[1]; self.running=True
  threading.Thread(target=self._accept,daemon=True).start(); threading.Thread(target=self._monitor,daemon=True).start(); return self
 def _accept(self):
  while self.running:
   try: c,_=self.sock.accept(); threading.Thread(target=self._client,args=(c,),daemon=True).start()
   except socket.timeout: pass
   except OSError: return
 def _client(self,c):
  f=c.makefile('rwb'); wid=None
  try:
   while self.running:
    m=read_message(f)
    if m is None:return
    typ=m['type']
    if typ=='register': wid=m['worker']; self.workers[wid]={'last':time.monotonic(),'status':'active'}; self.scheduler.register(wid); send_message(f,{'type':'registered'})
    elif typ=='heartbeat' and wid: self.workers[wid]['last']=time.monotonic()
    elif typ=='request':
     t=self.scheduler.next_task(wid); send_message(f,{'type':'task','chunk':t.__dict__} if t else {'type':'no_task','done':self.done.is_set()})
    elif typ=='result':
     accepted=self.commit_result(m['chunk_id'],PartialReport.from_dict(m['report'])); self.scheduler.complete(wid,m['chunk_id']); send_message(f,{'type':'ack','accepted':accepted}); self._check_done()
    elif typ=='error': self.workers[wid]['error']=m.get('message'); self.scheduler.requeue_worker(wid)
  except Exception as e:
   if wid: self.workers.setdefault(wid,{})['error']=str(e)
  finally:
   if wid: self.workers.setdefault(wid,{})['last']=0
   c.close()
 def commit_result(self,chunk_id,report):
  with self.lock:
   if chunk_id in self.partial_results:return False
   self.partial_results[chunk_id]=report; return True
 def _check_done(self):
  if len(self.partial_results)==len(self.scheduler.pending)+len(self.scheduler.assigned)+len(self.partial_results): self.done.set()
 def _monitor(self):
  while self.running:
   now=time.monotonic()
   for w,x in list(self.workers.items()):
    if x.get('status')=='active' and now-x.get('last',now)>self.heartbeat_timeout: x['status']='failed'; self.scheduler.requeue_worker(w)
   self._check_done(); time.sleep(.05)
 def wait_for_completion(self,timeout): return self.done.wait(timeout)
 def final_report(self): return merge_reports(self.partial_results.values())
 def status(self): return {'completed':len(self.partial_results),'total':len(self.partial_results)+len(self.scheduler.pending)+len(self.scheduler.assigned),'workers':self.workers}
 def stop(self): self.running=False; self.sock.close()
