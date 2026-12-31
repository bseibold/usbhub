"""Generate a criterion-to-finding index. A link does not mean a pass."""
from pathlib import Path
import csv, re
from collections import defaultdict
root=Path(__file__).resolve().parents[1]/'evidence'
checks=re.findall(r'^(\d+)\. (.+?) — (.+)$',(root.parent/'planning/CHECKLIST.md').read_text(),re.M)
links=defaultdict(list)
records=re.findall(r'^\| ([A-Z]+-\d+) · (P\d) · ([^·]+) · ([^|]+)\|', (root.parent/'FINDINGS.md').read_text(),re.M)
for code,priority,owner,keys in records:
    for key in keys.strip().split(','):
        bounds=list(map(int,key.split('–')))
        for i in range(bounds[0],bounds[-1]+1):
            links[i].append(code)
assert len(checks)==53 and set(links)==set(range(1,54))
with (root/'coverage.csv').open('w',newline='') as stream:
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(['criterion','topic','linked_findings','validation_required'])
    for i,topic,gate in checks:
        writer.writerow([i,topic,' '.join(links[int(i)]),gate])
