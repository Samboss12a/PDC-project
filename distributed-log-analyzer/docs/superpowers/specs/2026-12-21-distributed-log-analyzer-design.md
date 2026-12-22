# Distributed Log Analyzer — Build Design

## Intent

Build the semester PDC project proposed by the team: analyse Apache/Nginx-style
access logs using a sequential baseline, local multiprocessing, and a TCP
Master/Worker cluster. The cluster must demonstrate scheduling, recovery from a
failed worker, and measurable scalability rather than merely splitting work
across threads.

The primary audience is the project team and instructor. Success is a repeatable
command-line demo and test suite that produce the same report in every mode.

## Goals

- Parse common access-log lines and report status-code counts, error counts, top
  IPs, and requests per hour.
- Process a file by line-safe byte ranges, so chunks neither lose nor duplicate
  log lines.
- Provide sequential, multiprocessing, and distributed TCP modes.
- Implement static assignment, dynamic queue scheduling, and a practical
  Master-coordinated work-stealing policy.
- Detect unavailable Workers through heartbeats and safely reassign unfinished
  work without double-counting completed chunks.
- Expose live cluster state through a small Flask dashboard and JSON API.
- Generate deterministic synthetic logs and benchmark data; calculate speedup,
  efficiency, Amdahl estimates, and Karp-Flatt values.
- Test protocol, parsing, chunking, scheduling, recovery, aggregation, and
  equivalent results across modes.

## Non-goals

- No production authentication, encryption, persistent job database, or cloud
  deployment.
- No Hadoop/Spark compatibility or distributed file system.
- No arbitrary remote code execution: Workers receive only task descriptors.
- The dashboard is monitoring-only; it will not start or kill Workers.

## Constraints and key decisions

- Python standard library is used for the execution engine; Flask, psutil, and
  Matplotlib are optional extras declared in requirements.
- In LAN mode, every Worker must be able to open the same supplied log path
  (for example a mapped shared folder). The Master transmits only `chunk_id`,
  path, start byte, and end byte.
- Local tests use the same absolute local path for Master and Workers.
- Messages use newline-delimited JSON over TCP, with explicit message types.
- A completed `chunk_id` is committed once by the Master. Late or duplicate
  results are acknowledged but ignored, making retries idempotent.
- Heartbeats default to two seconds and timeout after ten seconds; both are
  configurable for fast automated tests.

## Approaches considered

1. **Single-machine simulation.** Simple, but would not verify real network
   registration, messages, or worker loss.
2. **TCP Master/Worker with a shared log file.** Selected. It directly matches
   the proposal, limits network traffic to descriptors and results, and runs on
   one machine or several LAN laptops.
3. **Transfer every chunk over TCP.** Removes the shared-path constraint but
   turns the project into a data-transfer exercise and obscures scheduling
   measurements.

## Architecture

```
CLI ──> Master ── TCP/JSON ──> Worker processes
            │                     │
            ├── task state         └── read assigned byte range
            ├── heartbeat monitor      map: parse → partial counters
            ├── result reducer
            └── Flask API/dashboard
                         │
                         └── benchmark reports and graphs
```

### Package layout

- `log_analyzer/parser.py`: access-log parser and partial-counter merge logic.
- `log_analyzer/chunking.py`: safe line-aligned byte-range chunking.
- `log_analyzer/models.py`: typed task, worker, and report data structures.
- `log_analyzer/protocol.py`: newline-delimited JSON encoding and validation.
- `log_analyzer/scheduler.py`: static, dynamic, and Master-coordinated
  work-stealing task assignment.
- `log_analyzer/master.py`: TCP server, task lifecycle, heartbeat detection,
  idempotent reduction, and status snapshots.
- `log_analyzer/worker.py`: registration, heartbeat thread, task execution,
  and result submission.
- `log_analyzer/modes.py`: sequential and local multiprocessing runners.
- `log_analyzer/dashboard.py`: Flask JSON endpoints and one-page dashboard.
- `log_analyzer/benchmark.py` and `log_analyzer/generator.py`: measurements,
  metrics, synthetic data, and charts.
- `log_analyzer/cli.py`: `generate`, `analyze`, `master`, `worker`, and
  `benchmark` subcommands.
- `tests/`: unit, protocol, integration, recovery, and CLI tests.

### Task lifecycle

1. Master creates unique tasks from line-aligned chunks: `pending → assigned`.
2. An idle Worker requests work. The scheduler returns a task or `no_task`.
3. Worker reads its byte interval, produces a serializable partial report, and
   sends `result` with its task id.
4. Master atomically records the first valid result: `assigned → complete`.
5. If a Worker misses its heartbeat deadline, its assigned non-complete tasks
   return to `pending`; any eventual late result can still win exactly once.
6. When every task is complete, Master merges reports and writes JSON/text
   summaries.

### Scheduling

- **Static:** stable round-robin task ownership allocated at worker registration
  after the intended worker count is known.
- **Dynamic:** every available Worker requests the next pending task from a
  Master FIFO queue.
- **Work stealing:** Master maintains per-Worker pending deques. An idle Worker
  requests a steal; Master moves one unassigned task from the fullest deque.
  This keeps scheduling authoritative and thread-safe while preserving the
  observable work-stealing behaviour.

## Interfaces

The CLI will use commands of this form:

```text
python -m log_analyzer generate --output logs/sample.log --lines 100000
python -m log_analyzer analyze logs/sample.log --mode sequential
python -m log_analyzer analyze logs/sample.log --mode multiprocessing --workers 4
python -m log_analyzer master logs/sample.log --port 9000 --scheduler dynamic
python -m log_analyzer worker --host 127.0.0.1 --port 9000 --name worker-1
python -m log_analyzer benchmark logs/sample.log --workers 1,2,4,8
```

Dashboard endpoints: `GET /`, `GET /api/status`, and `GET /api/report`.

## Verification plan

- Unit tests prove parser output, line-safe boundaries, counter merges,
  scheduling behaviour, metrics formulas, and JSON framing.
- Integration tests start a real Master plus local Worker threads/processes and
  compare distributed output to sequential output.
- Recovery integration test deliberately stops a Worker after assignment and
  asserts requeueing, completion, and exactly-once aggregate results.
- Dashboard test checks API status/report payloads.
- CLI smoke tests generate a log and run all supported local modes.
- A final `pytest` run is required; optional-dependency tests use installed
  packages rather than silently hiding core failures.

## Delivery sequence

1. Foundation: packaging, models, parser, generator, safe chunking, baseline.
2. Local parallel mode and performance metrics.
3. TCP protocol, Master/Worker lifecycle, dynamic scheduler, integration tests.
4. Static/work-stealing schedulers and fault recovery tests.
5. Dashboard, benchmark reports/graphs, documentation, and final verification.

## Builder calls

- Treat a shared readable path as a preflight requirement in multi-laptop mode;
  report a clear error when a Worker cannot open it.
- Keep the test suite fast by using tiny chunks and shortened heartbeat values.
- Make worker termination/reassignment testable through a deliberate worker
  test hook, never through timing alone.
