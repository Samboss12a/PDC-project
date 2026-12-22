def speedup(sequential,parallel): return sequential/parallel
def efficiency(s,p): return s/p
def karp_flatt(s,p): return (1/s-1/p)/(1-1/p)
def amdahl_speedup(f,p): return 1/(f+(1-f)/p)
