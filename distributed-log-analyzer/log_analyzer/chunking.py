from pathlib import Path
from .models import Chunk
def make_chunks(path, target_bytes=65536):
    path=str(Path(path).resolve()); size=Path(path).stat().st_size; chunks=[]; start=0; i=0
    with open(path,'rb') as f:
        while start<size:
            f.seek(min(start+target_bytes,size)); f.readline(); end=f.tell() or size
            if end<=start: end=size
            chunks.append(Chunk(str(i),path,start,min(end,size))); start=end; i+=1
    return chunks
