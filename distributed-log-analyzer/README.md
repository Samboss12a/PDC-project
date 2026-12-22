# Distributed Log File Analyzer

A Python Parallel & Distributed Computing project that analyses Apache/Nginx-style access logs using three modes: sequential, multiprocessing, and TCP Master/Worker workers. It reports status codes, error lines, top IP addresses, and hourly request counts.

## Setup

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
```

## Local demonstration

```powershell
python -m log_analyzer generate --output generated_logs/sample.log --lines 100000
python -m log_analyzer analyze generated_logs/sample.log --mode sequential
python -m log_analyzer analyze generated_logs/sample.log --mode multiprocessing --workers 4
```

## Distributed demonstration

Start the Master on the machine hosting a log path that every Worker can read:

```powershell
python -c "from log_analyzer.master import Master; import time; m=Master(r'X:\shared\sample.log').start(port=9000); time.sleep(600)"
python -c "from log_analyzer.worker import Worker; Worker('MASTER_IP',9000,'worker-1').run()"
```

For LAN use, map the same shared folder at the same path on every worker. The Master sends byte-range descriptors, not log contents. Workers heartbeat every two seconds; a worker that misses ten seconds is marked failed and its unfinished chunks are reassigned.

## Scheduling and testing

`dynamic` uses a shared Master queue; `static` assigns stable queues; `work-stealing` moves pending tasks from the fullest queue when a Worker is idle. Run `python -m pytest -q` for parser, chunking, local parallel, TCP, and metrics coverage.
