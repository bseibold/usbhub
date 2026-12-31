"""Sensitivity cases only. These ideal switches have no IC protection or control model."""
import csv, subprocess, re, tempfile
from pathlib import Path
from itertools import product
from math import isclose

def measure(lines, expected):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'case.cir'
        path.write_text('CH634X sensitivity screen\n'+lines+'\n.end\n')
        p=subprocess.run(['ngspice','-n','-b',str(path)],capture_output=True,text=True,check=True)
        result={}
        for name in expected:
            found=re.search(r'^'+name+r'\s*=\s*([-+.0-9eE]+)',p.stdout,re.M)
            if not found: raise ValueError(p.stdout[-1000:]+p.stderr[-300:])
            result[name]=float(found[1])
        return result

def ramp(c,r,t):
    # Ramp applied at the equivalent Thevenin source. C initially empty.
    return measure(f"""Vdrive in 0 PWL(0 0 {t}m 5)
Rpath in out {r}
Cbank out 0 {c}u
.tran 1u 12m
.meas tran peak_a MAX par('-i(Vdrive)')
.meas tran charge_c INTEG par('-i(Vdrive)') from=0 to=12m
.meas tran end_v FIND v(out) at=12m""",['peak_a','charge_c','end_v'])

def transfer(c,r,load,gap):
    # Ideal break-before-make. Controlled transitions are 10 ns.
    return measure(f"""Vaux a 0 5
Raux a aa .10
Vpc p 0 5
Rpc p pp {r}
Saux aa bus x 0 ideal
Spc pp bus y 0 ideal
.model ideal SW(Ron=0.001 Roff=1e9 Vt=0.5 Vh=0.01)
Vx x 0 PWL(0 1 50u 1 50.01u 0)
Vy y 0 PWL(0 0 {50+gap}u 0 {50.01+gap}u 1)
Cbank bus 0 {c}u
Iload bus 0 {load}
.tran 0.1u 2m
.meas tran low_v MIN v(bus) from=49u to=2m
.meas tran peak_a MAX par('-i(Vpc)')
.meas tran end_v FIND v(bus) at=2m""",['low_v','peak_a','end_v'])

if __name__=='__main__':
    rows=[]
    for c,r,t in product([100.1,200,585,985.4],[.10,.30],[.5,1.7,5]):
        v=ramp(c,r,t)
        if not isclose(v['charge_c'],c*5e-6,rel_tol=.001):raise ValueError(v)
        rows.append(dict(case='ramp',cap_uF=c,path_ohm=r,ramp_ms=t,**v))
    for c,r,load,gap in product([200,585],[.10,.30],[.5,2,2.5],[8,100]):
        v=transfer(c,r,load,gap)
        if abs(v['end_v']-(5-load*(r+.001)))>.002:raise ValueError(v)
        rows.append(dict(case='transfer',cap_uF=c,path_ohm=r,load_a=load,gap_us=gap,**v))
    with (Path(__file__).resolve().parents[1]/'evidence/power_sweep.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,'case cap_uF path_ohm ramp_ms load_a gap_us peak_a charge_c low_v end_v'.split(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows),'cases checked')
