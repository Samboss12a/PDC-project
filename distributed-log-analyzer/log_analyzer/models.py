from dataclasses import dataclass, field
from collections import Counter

@dataclass(frozen=True)
class Chunk:
    chunk_id: str; path: str; start: int; end: int

@dataclass
class PartialReport:
    status_counts: Counter = field(default_factory=Counter)
    ip_counts: Counter = field(default_factory=Counter)
    hour_counts: Counter = field(default_factory=Counter)
    error_count: int = 0
    lines: int = 0
    def to_dict(self):
        return {'status_counts': dict(self.status_counts), 'ip_counts': dict(self.ip_counts), 'hour_counts': dict(self.hour_counts), 'error_count': self.error_count, 'lines': self.lines}
    @classmethod
    def from_dict(cls, d):
        return cls(Counter(d.get('status_counts',{})), Counter(d.get('ip_counts',{})), Counter(d.get('hour_counts',{})), d.get('error_count',0), d.get('lines',0))
