import threading
from log_analyzer.generator import generate_log
from log_analyzer.modes import run_sequential,run_multiprocessing
from log_analyzer.master import Master
from log_analyzer.worker import Worker
from log_analyzer.benchmark import speedup,efficiency,karp_flatt,amdahl_speedup
from log_analyzer.dashboard import create_app

def test_all_modes_and_metrics(tmp_path):
 p=generate_log(tmp_path/'x.log',40,seed=2); seq=run_sequential(p,target_bytes=100)
 assert seq.to_dict()==run_multiprocessing(p,2,100).to_dict()
 master=Master(p,target_bytes=100,heartbeat_timeout=.5).start()
 thread=threading.Thread(target=Worker('127.0.0.1',master.port,'w',.05).run,daemon=True);thread.start()
 assert master.wait_for_completion(5)
 assert master.final_report().to_dict()==seq.to_dict(); master.stop()
 assert speedup(8,2)==4 and efficiency(4,2)==2 and round(karp_flatt(2,4),3)==.333 and amdahl_speedup(.1,2)>1

def test_dashboard_status_endpoint(tmp_path):
 p=generate_log(tmp_path/'x.log',2); master=Master(p)
 response=create_app(master).test_client().get('/api/status')
 assert response.status_code==200 and response.json['completed']==0
