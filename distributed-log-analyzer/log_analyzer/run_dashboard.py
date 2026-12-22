"""One-click local demonstration dashboard."""
import threading
import webbrowser
from pathlib import Path

from .dashboard import create_app
from .generator import generate_log
from .master import Master
from .worker import Worker

def prepare_demo(log_path: Path, workers: int = 1):
    log_path = Path(log_path)
    if not log_path.exists():
        generate_log(log_path, 10_000)
    master = Master(log_path, target_bytes=16_384).start()
    worker = Worker('127.0.0.1', master.port, 'local-worker', heartbeat_interval=1)
    threading.Thread(target=worker.run, daemon=True).start()
    return master, worker

def main():
    root = Path.cwd()
    master, _worker = prepare_demo(root / 'generated_logs' / 'dashboard_sample.log')
    app = create_app(master)
    url = 'http://127.0.0.1:5050'
    threading.Timer(1, lambda: webbrowser.open(url)).start()
    print(f'Dashboard running at {url}. Keep this window open; press Ctrl+C to stop.')
    try:
        app.run(host='127.0.0.1', port=5050, debug=False, use_reloader=False)
    finally:
        master.stop()

if __name__ == '__main__':
    main()
