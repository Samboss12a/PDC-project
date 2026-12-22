# Distributed Log Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver a tested Python distributed log analyser with sequential, multiprocessing, and TCP Master/Worker modes.

**Architecture:** A pure-Python core parses byte-range chunks into mergeable reports. A Master owns task state and exposes a newline-delimited JSON TCP protocol; Workers read shared paths, submit idempotent results, and heartbeat. Flask renders only snapshots supplied by the Master.

**Tech Stack:** Python 3.11+, standard library, pytest, Flask, psutil, Matplotlib.

**Spec:** `docs/superpowers/specs/2026-12-21-distributed-log-analyzer-design.md`

## Global Constraints

- Python standard library is used for the execution engine; Flask, psutil, and Matplotlib are optional extras declared in requirements.
- LAN Workers must be able to open the same supplied log path; Master sends only `chunk_id`, path, start byte, and end byte.
- Messages use newline-delimited JSON with explicit message types.
- A Master commits each `chunk_id` result only once; duplicates are ignored.
- Heartbeats default to 2 seconds, with a 10-second timeout, and are configurable.
- Tests use tiny chunks and shortened heartbeat timeouts.

## Review Focus

- Blank/malformed log lines must not crash a run; Task 1 parser tests pin this behavior.
- A line crossing a byte boundary must appear exactly once; Task 2 chunking tests pin this behavior.
- A duplicate or late TCP result must not double-count a chunk; Task 4 tests pin this behavior.
- A Worker that cannot read the configured shared path must surface a useful error; Task 4 integration test pins this behavior.
- A dead Worker with an assigned task must trigger reassignment and an identical final report; Task 5 recovery test pins this behavior.

### Task 1: Core data model, parser, generator, and baseline

**Files:**
- Create: `pyproject.toml`, `requirements.txt`, `log_analyzer/__init__.py`, `log_analyzer/models.py`, `log_analyzer/parser.py`, `log_analyzer/generator.py`, `log_analyzer/modes.py`
- Test: `tests/test_parser.py`, `tests/test_generator.py`, `tests/test_modes.py`

**Interfaces:**
- Produces: `PartialReport`, `parse_line(line)`, `analyse_lines(lines)`, `merge_reports(reports)`, `generate_log(path, lines, seed)`, and `run_sequential(path, chunks)`.

- [ ] Write parser and merge tests, including malformed lines, expected Counter values, and associative merges.
- [ ] Run `pytest tests/test_parser.py -v`; expect import failure.
- [ ] Implement immutable task/report models and parser functions in `models.py` and `parser.py`.
- [ ] Run `pytest tests/test_parser.py -v`; expect pass.
- [ ] Write deterministic generator and sequential baseline tests.
- [ ] Implement `generate_log` and `run_sequential` with text/JSON serializable reports.
- [ ] Run `pytest tests/test_generator.py tests/test_modes.py -v`; expect pass.
- [ ] Commit `feat: add parsing baseline and log generator`.

### Task 2: Line-safe byte chunking and multiprocessing mode

**Files:**
- Create: `log_analyzer/chunking.py`
- Modify: `log_analyzer/modes.py`
- Test: `tests/test_chunking.py`, `tests/test_multiprocessing.py`

**Interfaces:**
- Consumes: `analyse_lines`, `merge_reports`.
- Produces: `Chunk`, `make_chunks(path, target_bytes)`, `analyse_chunk(chunk)`, `run_multiprocessing(path, workers, target_bytes)`.

- [ ] Write tests that reconstruct a small file from chunks without duplicate/missing lines and compare multiprocess output to sequential output.
- [ ] Run `pytest tests/test_chunking.py tests/test_multiprocessing.py -v`; expect failure.
- [ ] Implement byte-range alignment and a process-pool runner that merges `PartialReport` results.
- [ ] Run the two tests; expect pass.
- [ ] Commit `feat: add line-safe chunks and multiprocessing mode`.

### Task 3: Protocol and scheduler state machine

**Files:**
- Create: `log_analyzer/protocol.py`, `log_analyzer/scheduler.py`
- Test: `tests/test_protocol.py`, `tests/test_scheduler.py`

**Interfaces:**
- Consumes: `Chunk`.
- Produces: `send_message(file, message)`, `read_message(file)`, `Scheduler(strategy, chunks)`, `register(worker_id)`, `next_task(worker_id)`, `complete(worker_id, chunk_id)`, `requeue_worker(worker_id)`.

- [ ] Write newline JSON framing and invalid-message tests.
- [ ] Implement protocol validation and framing; run `pytest tests/test_protocol.py -v` successfully.
- [ ] Write static, dynamic, and fullest-deque stealing scheduler tests.
- [ ] Implement scheduler task transitions and requeueing; run `pytest tests/test_scheduler.py -v` successfully.
- [ ] Commit `feat: add message protocol and task scheduling`.

### Task 4: TCP Master/Worker distributed run

**Files:**
- Create: `log_analyzer/master.py`, `log_analyzer/worker.py`
- Test: `tests/test_cluster.py`

**Interfaces:**
- Consumes: `Scheduler`, protocol functions, `analyse_chunk`, `merge_reports`.
- Produces: `Master(path, strategy, heartbeat_timeout)`, `Master.start()`, `Master.status()`, `Master.final_report()`, `Worker(host, port, name).run()`.

- [ ] Write a real localhost Master/Worker integration test asserting distributed report equals sequential report and duplicate result idempotence.
- [ ] Run `pytest tests/test_cluster.py -v`; expect failure.
- [ ] Implement Master connection handling, Worker registration/work/complete messages, result commits, and status snapshots.
- [ ] Add a Worker file-access error message and test it against an unreadable path.
- [ ] Run `pytest tests/test_cluster.py -v`; expect pass.
- [ ] Commit `feat: add TCP master worker cluster`.

### Task 5: Heartbeats and fault recovery

**Files:**
- Modify: `log_analyzer/master.py`, `log_analyzer/worker.py`
- Test: `tests/test_recovery.py`

**Interfaces:**
- Consumes: Master and Worker lifecycle interfaces.
- Produces: configurable worker heartbeat interval, Master timeout monitor, and test-only worker stop hook.

- [ ] Write a test that stops a Worker after it is assigned work, observes requeueing, and asserts an identical final report.
- [ ] Run `pytest tests/test_recovery.py -v`; expect failure.
- [ ] Implement heartbeat sending/monitoring and safe reassignment of incomplete tasks.
- [ ] Run `pytest tests/test_recovery.py -v`; expect pass.
- [ ] Commit `feat: add heartbeat recovery`.

### Task 6: CLI, dashboard, benchmark metrics, and documentation

**Files:**
- Create: `log_analyzer/cli.py`, `log_analyzer/dashboard.py`, `log_analyzer/benchmark.py`, `README.md`
- Modify: `pyproject.toml`, `requirements.txt`
- Test: `tests/test_cli.py`, `tests/test_dashboard.py`, `tests/test_benchmark.py`

**Interfaces:**
- Consumes: generator, local modes, Master/Worker, `Master.status()` and `Master.final_report()`.
- Produces: `python -m log_analyzer` commands, Flask `create_app(master)`, `speedup`, `efficiency`, `karp_flatt`, and `amdahl_speedup`.

- [ ] Write metric-formula, dashboard JSON endpoint, and CLI generate/analyse smoke tests.
- [ ] Run their test modules; expect failure.
- [ ] Implement the CLI subcommands, read-only dashboard/API, benchmark records and optional charts.
- [ ] Run `pytest tests/test_cli.py tests/test_dashboard.py tests/test_benchmark.py -v`; expect pass.
- [ ] Document setup, local demo, shared-path LAN demo, scheduling comparison, and test commands in README.
- [ ] Run `pytest -v`; expect all tests pass.
- [ ] Commit `feat: add dashboard benchmark and CLI`.

## Self-review

- Spec coverage: each stated feature maps to Tasks 1–6; LAN file access and idempotence are explicit in Task 4, recovery in Task 5, and graphs/dashboard in Task 6.
- Type consistency: `PartialReport`, `Chunk`, `Scheduler`, `Master`, and `Worker` are defined before their consumers.
- Review focus: each likely user-facing failure is pinned to its owning task.
- Proportion: the plan specifies interfaces and verifiable outcomes without prescribing implementation bodies.
