from pathlib import Path

from log_analyzer.run_dashboard import prepare_demo

def test_prepare_demo_creates_log_and_cluster(tmp_path: Path):
    master, worker = prepare_demo(tmp_path / 'demo.log', workers=1)
    assert master.port > 0
    assert (tmp_path / 'demo.log').exists()
    worker.stop_event.set()
    master.stop()
