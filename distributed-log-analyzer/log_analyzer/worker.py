import socket,time,threading
from .protocol import send_message,read_message
from .models import Chunk
from .modes import analyse_chunk
class Worker:
 def __init__(self,host,port,name,heartbeat_interval=2): self.host=host;self.port=port;self.name=name;self.heartbeat_interval=heartbeat_interval;self.stop_event=threading.Event()
 def run(self):
  s=socket.create_connection((self.host,self.port)); f=s.makefile('rwb'); send_message(f,{'type':'register','worker':self.name}); read_message(f)
  def beat():
   while not self.stop_event.wait(self.heartbeat_interval): send_message(f,{'type':'heartbeat'})
  threading.Thread(target=beat,daemon=True).start()
  while not self.stop_event.is_set():
   send_message(f,{'type':'request'}); m=read_message(f)
   if m['type']=='no_task':
    if m.get('done'): break
    time.sleep(.02);continue
   try:
    c=Chunk(**m['chunk']); r=analyse_chunk(c); send_message(f,{'type':'result','chunk_id':c.chunk_id,'report':r.to_dict()});read_message(f)
   except OSError as e: send_message(f,{'type':'error','message':f'cannot read shared log path: {e}'});break
  self.stop_event.set();s.close()
