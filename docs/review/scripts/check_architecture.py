"""Read-only topology and threshold regression for CH634X. Requires sexpdata."""
from pathlib import Path
import sexpdata

def fields(obj, key):
    return [v for v in obj if isinstance(v, list) and str(v[0]) == key]

root = Path(__file__).resolve().parents[3]
board = sexpdata.loads((root / "hub-ch634x/hub-ch634x.kicad_pcb").read_text())
values, nets, dnp = {}, {}, set()
for fp in fields(board, "footprint"):
    props = {p[1]: p[2] for p in fields(fp, "property")}
    ref = props["Reference"]
    values[ref] = props["Value"]
    if any("dnp" in map(str, a) for a in fields(fp, "attr")):
        dnp.add(ref)
    for pad in fields(fp, "pad"):
        for net in fields(pad, "net"):
            nets[ref, pad[1]] = net[1]

def check(condition, message):
    if not condition:
        raise ValueError(message)

def net(name, *pins):
    for pin in pins:
        check(nets.get(tuple(pin.split("."))) == name, f"Check {pin} on {name}")

check(values["U1"] == "CH634X" and values["U6"] == "TPS2116DRL", "Review IC changes")
check("J7" in dnp and "J2" not in dnp, "Review supply variant")
net("GND", "U1.45", "U1.49", "R4.2", "R5.2", "R6.2", "R8.2", "R10.2")
check(nets["U1","44"].startswith("unconnected-"), "Review PDHUB strap")
net("PC_VBUS", "J1.A4", "U6.6", "R3.1")
net("/~{RESET}", "U1.46", "R3.2", "R4.1")
net("/Power/CHG_VBUS", "J2.A4", "J7.1", "U5.4", "R7.1")
net("/Power/CHG_FB", "U5.1", "R7.2", "R8.1")
net("/Power/CHG_5V", "U5.3", "U6.3", "U6.5", "R9.1")
net("/Power/MUX_PR1", "R9.2", "R10.1", "U6.4")
net("+5V", "U6.2", "U6.7", "U1.36")
for i in (1, 2):
    name = f"/Power/CHG_CC{i}"
    print(name, sorted(p for p, n in nets.items() if n == name))
for i, sw in enumerate(("U7", "U10", "U14", "U17"), 1):
    r = 8 + 4*i
    check(values[sw] == "CH217A", sw)
    check(values[f"R{r}"] == ("30k" if i == 2 else "51k"), f"Check R{r}")
    check(values[f"D{7+i}"] == "1N4148WS", "Check FLAG diode")
    net("+5V", sw+".6")
    net("GND", sw+".2", f"R{r}.2")
    net("+3V3", f"R{r+1}.1", f"R{r+2}.1")
    net(f"~{{PWREN{i}}}", f"U1.{26+2*i}", sw+".4", f"R{r+1}.2")
    net(f"~{{OVCUR{i}}}", f"U1.{25+2*i}", sw+".3", f"R{r+2}.2")
    net(f"/Ports/ISET{i}", sw+".5", f"R{r}.1")
    pins = ("A4","B4","A9","B9") if i == 2 else ("1",)
    net(f"/Ports/VBUS{i}", sw+".1", *(f"J{i+2}.{pin}" for pin in pins))
    print(f"Branch {i}: {sw} -> J{i+2}, R{r} = {values[f'R{r}']}")
for name, top, bottom, limits in (("U5 OVP","R7","R8",(1.21,1.26,1.31)),
                                  ("U6 priority","R9","R10",(.92,1,1.08))):
    ratio = float(values[top].removesuffix("k")) / float(values[bottom].removesuffix("k"))
    for tol in (0, .01):
        trip = [v*(1+ratio*(1+t)/(1-t)) for v,t in zip(limits,(-tol,0,tol))]
        print(name, f"R tolerance {tol:.0%}", " / ".join(f"{x:.3f}" for x in trip), "V")

# Screening, not guaranteed assembly limits. Temperature is local to resistors.
def bounds(top, bottom, lo, hi, temp, leakage=0., tolerance=.01, ppm=100):
    drift = abs(temp-25)*ppm*1e-6
    low = (1-tolerance)*(1-drift)
    high = (1+tolerance)*(1+drift)
    return (lo*(1+top*low/(bottom*high))-leakage*top*high,
            hi*(1+top*high/(bottom*low))+leakage*top*high)

for ref, value in zip(("R7","R8","R9","R10"),("51k","15k","100k","33k")):
    check(values[ref] == value, f"Update margin inputs for {ref}")
for temp in (-40,0,25,60,85):
    ovp = bounds(51000,15000,1.21,1.31,temp)
    pr = bounds(100000,33000,.92,1.08,temp,1e-7)
    print(temp, "C: OVP min/max, priority min/max, margins above 5.25 and below 5.50 V",
          *(f"{v:.4f}" for v in (*ovp,*pr,ovp[0]-5.25,5.50-ovp[1])))
print("Precision R only at 85 C:",bounds(51000,15000,1.21,1.31,85,tolerance=.001,ppm=25))
check(5.25/1.21 > 5.50/1.31, "Reassess divider feasibility")

# Nameplate capacitance by node, independent of any switch timing assumption.
from collections import defaultdict
caps = defaultdict(float)
for ref, value in values.items():
    if not ref.startswith("C") or ref in dnp or nets.get((ref,"2")) != "GND":
        continue
    for suffix, factor in (("uF",1.),("nF",.001),("pF",.000001)):
        if value.endswith(suffix):
            caps[nets[ref,"1"]] += float(value.removesuffix(suffix))*factor
            break
    else:
        raise ValueError(f"Unknown capacitor value {ref} {value}")
print("DNP", sorted(dnp))
for node, cap in sorted(caps.items()):
    print(node, round(cap,6), "uF")
