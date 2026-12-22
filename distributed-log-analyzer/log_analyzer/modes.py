from concurrent.futures import ProcessPoolExecutor
from .chunking import make_chunks
from .parser import analyse_lines, merge_reports
def analyse_chunk(chunk):
    with open(chunk.path,'rb') as f: f.seek(chunk.start); data=f.read(chunk.end-chunk.start).decode('utf8',errors='replace')
    return analyse_lines(data.splitlines(True))
def run_sequential(path, target_bytes=65536): return merge_reports(analyse_chunk(c) for c in make_chunks(path,target_bytes))
def run_multiprocessing(path, workers=2, target_bytes=65536):
    chunks=make_chunks(path,target_bytes)
    with ProcessPoolExecutor(max_workers=workers) as pool: return merge_reports(pool.map(analyse_chunk,chunks))
