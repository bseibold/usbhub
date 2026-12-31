"""Consistency checks for the Phase 1 reports. Run with .venv/bin/python -B."""
import csv
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

scripts = Path(__file__).resolve().parent
review = scripts.parent
here = review / "evidence"
def require(test, msg):
    if not test:
        raise ValueError(msg)

for path in review.parent.rglob("*.md"):
    for link in re.findall(r'\]\(([^)]+)\)', path.read_text()):
        if not link.startswith("https:"):
            require((path.parent/link).exists(), link)
checks = re.findall(r'^(\d+)\. ', (review/"planning/CHECKLIST.md").read_text(), re.M)
require(list(map(int,checks)) == list(range(1,54)), "checklist IDs")
rows = re.findall(r'^\| ([A-Z]+-\d+) · (P\d) · ([^·]+) · ([^|]+)\|', (review/"FINDINGS.md").read_text(),re.M)
require(len(rows) == len({x[0] for x in rows}) and len(rows)>=45,"finding IDs")
# Review decisions are distinct from maintainer implementation choices.
entries = [line.split("|")[1:-1] for line in (review/"FINDINGS.md").read_text().splitlines()
           if re.match(r"^\| [A-Z]+-\d+ ·", line)]
require(len(entries) == len(rows) == 54, "register size")
for entry in entries:
    require(len(entry) == 5 and entry[-1].strip(), "missing implementation field")
    if "**Withdraw.**" in entry[3]:
        require(entry[-1].strip() == "N/A", "withdrawn claim assigned for implementation")
decisions = dict(re.findall(
    r"^\| ([A-Z]+-\d+) · [^\n]+?\| \*\*(Stands|Conditional|Verify|Withdraw)\.\*\*",
    (review/"FINDINGS.md").read_text(), re.M))
require(Counter(decisions.values()) == Counter(Stands=3, Conditional=20, Verify=28, Withdraw=3)
        and len(decisions) == len(rows), "counter-review dispositions")
priorities = {row[0]: row[1] for row in rows}
require({k for k,v in priorities.items() if v == "P0"} ==
        {"PWR-01","PWR-02","PWR-03","PWR-05","USB-08"}, "P0 decisions")
require(priorities["PWR-04"] == "P1", "inrush priority")
require({k for k,v in decisions.items() if v == "Stands"} == {"PWR-01","PWR-03","SI-05"},
        "confirmed conflicts")
require({k for k,v in decisions.items() if v == "Withdraw"} ==
        {"USB-01","SI-01","PCB-02"}, "withdrawn claims")
for folder in ("reports", "planning"):
    for path in (review/folder).glob("*.md"):
        require("](../FINDINGS.md)" in path.read_text(), str(path))
covered = set()
for name, priority, owner, refs in rows:
    for ref in refs.strip().split(","):
        span = list(map(int,ref.split("–")))
        covered.update(range(span[0],span[-1]+1))
require(covered == set(range(1,54)), "criteria coverage "+str(set(range(1,54))-covered))
with (here/"port-transitions.csv").open() as f:
    cases = list(csv.DictReader(f))
require(len(cases)==64,"transition count")
seen = set()
for case in cases:
    a = int(case["initial_P4P3P2P1"],2)
    b = int(case["target_P4P3P2P1"],2)
    bit = int(case["physical_branch"])-1
    require(0<=a<16 and 0<=bit<4 and b==a^(1<<bit),case)
    require(case["connector"]==f"J{bit+3}" and case["action"]==("on" if a<b else "off"),case)
    seen.add((a,b))
require(len(seen)==64,"duplicate cases")
require(subprocess.check_output([sys.executable,"-B",str(scripts/"pairs.py")])==(here/"pairs.csv").read_bytes(),"pair data out of date")
require(subprocess.check_output([sys.executable,"-B",str(scripts/"returns.py")])==(here/"returns.csv").read_bytes(),"return data out of date")
with (here/"returns.csv").open() as f:
    geometry=list(csv.DictReader(f))
require(sum(r["layer"]=="via" for r in geometry)==14,"USB via count changed")
require(sum(bool(r["over_other_zone_mm"]) for r in geometry)==4,"reassess reference crossings")
drc=json.loads((here/"drc.json").read_text())
require(not drc["unconnected_items"] and not drc["schematic_parity"], "review DRC baseline")
require(Counter(v["type"] for v in drc["violations"]) ==
        Counter(starved_thermal=19, lib_footprint_mismatch=8, silk_edge_clearance=2,
                silk_overlap=3, copper_sliver=1), "update PCB-01 and PCB-03")
require(all(v["severity"]=="warning" for v in drc["violations"]), "DRC severity")
erc = json.loads((here/"erc.json").read_text())
require([v["severity"] for sheet in erc["sheets"] for v in sheet["violations"]] ==
        ["warning"], "ERC warning baseline")
def table(name):
    with (here/name).open() as stream:
        return list(csv.DictReader(stream))

parts=table('footprints.csv')
require(len(parts)==137 and all(r['library_pad_comparison']=='same' for r in parts),'library pad comparison')
require({r['ref'] for r in parts if r['pcb_population']=='DNP'}=={'J7','C56'},'assembly variants')
contacts=table('usb_paths.csv')
require(Counter(r['connector'] for r in contacts)=={'J1':14,'J3':6,'J4':14,'J5':6,'J6':6},'connector count')
require(len({r['series_cap'] for r in contacts if r['series_cap']})==14,'TX caps')
for r in contacts:
    require(r['protected_pin'] and r['U1_pad'],'missing USB endpoint')
cases=table('power_sweep.csv')
require(Counter(r['case'] for r in cases)=={'ramp':24,'transfer':24},'sweep coverage')
for case in cases:
    if case['case']=='ramp':
        require(abs(float(case['charge_c'])/(5e-6*float(case['cap_uF']))-1)<.001,'charge')
    else:
        expected=5-float(case['load_a'])*(.001+float(case['path_ohm']))
        require(abs(expected-float(case['end_v']))<.002,'DC handover')
models=table('impedance.csv')
z=[float(r['differential_ohm']) for r in models]
require(len(z)==12 and abs(z[1]-z[2])<.5 and abs(z[2]-z[3])<.02,'numerical convergence')
require(len({r['pair'] for r in table('spacing.csv')})==19,'pair spacing coverage')
require(all(float(r['min_other_gap_mm'])>0 for r in table('spacing.csv')),'copper overlap')
coverage=table('coverage.csv')
require(len(coverage)==53 and {int(r['criterion']) for r in coverage}==covered,'checklist index')
for entry in coverage:
    required=set()
    for name,priority,owner,refs in rows:
        for ref in refs.strip().split(','):
            span=list(map(int,ref.split('–')))
            if span[0]<=int(entry['criterion'])<=span[-1]:required.add(name)
    require(set(entry['linked_findings'].split())==required,entry['criterion'])
thermal=table('thermal.csv')
require(len(thermal)==16,'thermal case count')
for case in thermal:
    a,t=float(case['ambient_C']),float(case['shell_C'])
    heat=sum(float(case[k]) for k in ('U1_W','U5_W','U6_W','switches_W'))
    loss=float(case['area_m2'])*(float(case['h_W_m2K'])*(t-a)+.85*5.670374419e-8*((t+273.15)**4-(a+273.15)**4))
    require(abs(heat-loss)<.003,'thermal balance')
require(sum(float(r['shell_C'])>53 for r in thermal)==3,'material screen')
require({r['net'] for r in table('emc_routes.csv')}=={'/XI','/XO','/VSW','/~{RESET}','/Power/MUX_PR1','/Power/CHG_FB'},'EMC nets')
mechanical=(here/'mechanical.txt').read_text()
require(mechanical.count('reported problems 0')==2,'nominal mechanical check')
for count in [2354,1878]:
    require(f'{count} of {count} pairs checked, 0 problems' in mechanical,'mechanical evidence incomplete')
print(Counter(x[1] for x in rows), "53 criteria, 64 transition definitions, 137 footprint comparisons, 46 contact paths, 48 ngspice cases, 12 impedance cases, 19 pairs, 16 heat balances, two STEP reports, EMC inventory and local links checked")
