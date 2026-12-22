import re
from collections import Counter
from .models import PartialReport
PATTERN=re.compile(r'^(?P<ip>\S+) .*?\[(?:\d{2}/\w{3}/\d{4}):(?P<hour>\d{2}):.*?\].*?"\s+(?P<status>\d{3})\s+')
def parse_line(line):
    m=PATTERN.match(line)
    return m.groupdict() if m else None
def analyse_lines(lines):
    r=PartialReport()
    for line in lines:
        x=parse_line(line)
        if x:
            r.lines+=1; r.status_counts[x['status']]+=1; r.ip_counts[x['ip']]+=1; r.hour_counts[x['hour']]+=1; r.error_count += x['status'].startswith(('4','5'))
    return r
def merge_reports(reports):
    r=PartialReport()
    for x in reports:
        r.status_counts.update(x.status_counts); r.ip_counts.update(x.ip_counts); r.hour_counts.update(x.hour_counts); r.error_count+=x.error_count; r.lines+=x.lines
    return r
