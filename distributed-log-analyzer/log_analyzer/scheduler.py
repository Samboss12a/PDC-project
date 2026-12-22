from collections import deque
class Scheduler:
 def __init__(self,strategy,chunks): self.strategy=strategy; self.pending=deque(chunks); self.assigned={}; self.queues={}; self.workers=[]
 def register(self,w):
  if w not in self.workers: self.workers.append(w); self.queues[w]=deque()
  if self.strategy in ('static','work-stealing'):
   while self.pending:
    for x in self.workers:
     if self.pending: self.queues[x].append(self.pending.popleft())
 def next_task(self,w):
  q=self.queues.get(w,deque()) if self.strategy in ('static','work-stealing') else self.pending
  if not q and self.strategy=='work-stealing':
   donors=[x for x in self.workers if self.queues[x]]
   if donors: q=self.queues[max(donors,key=lambda x:len(self.queues[x]))]
  if not q:return None
  t=q.popleft(); self.assigned[t.chunk_id]=(w,t); return t
 def complete(self,w,c): self.assigned.pop(c,None)
 def requeue_worker(self,w):
  for c,(owner,t) in list(self.assigned.items()):
   if owner==w:
    if self.strategy=='dynamic': self.pending.appendleft(t)
    else:
     recipients=[x for x in self.workers if x!=w] or [w]
     self.queues[min(recipients,key=lambda x:len(self.queues[x]))].appendleft(t)
    self.assigned.pop(c)
