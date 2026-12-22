import random
from pathlib import Path
def generate_log(path, lines, seed=1):
    rng=random.Random(seed); path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf8') as f:
        for i in range(lines):
            status=rng.choice([200,200,200,404,500]); hour=i%24; ip=f'10.0.0.{rng.randint(1,20)}'
            f.write(f'{ip} - - [01/Jan/2026:{hour:02}:00:00 +0000] "GET /item/{i} HTTP/1.1" {status} {rng.randint(10,900)} "-" "generator"\n')
    return path
