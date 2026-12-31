"""Static footprint, decoupling, ESD and USB endpoint screening, in mm."""
import csv,math,os,sexpdata,contextlib,io
from pathlib import Path
from collections import defaultdict
with contextlib.redirect_stdout(io.StringIO()):
    from check_architecture import board,fields,root,values,nets,dnp
out=Path(__file__).resolve().parents[1]/'evidence'
lib=Path(os.environ["KICAD10_FOOTPRINT_DIR"])
def sub(x,k):
    return next(iter(fields(x,k)),[None])[1:]
def get(x,k):
    return next(iter(sub(x,k)),None)
def export(name,cols,rows):
    with (out/name).open('w',newline='') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(cols.split())
        w.writerows(rows)
def shape(fp):
    angle=(sub(fp,'at')[2:] or [0])[0]
    result=[]
    for p in fields(fp,'pad'):
        x,y,*a=sub(p,'at')
        orientation=((a or [0])[0]-angle)%360
        attrs=[]
        for v in p[4:]:
            k=str(v[0])
            if k in ('at','net','uuid','pinfunction','pintype'):continue
            if k=='remove_unused_layers' and str(v[1])=='no':continue
            if k=='layers':v=[v[0],*sorted(v[1:])]
            attrs.append(sexpdata.dumps(v))
        attrs.sort()
        result.append((p[1],str(p[2]),str(p[3]),x,y,orientation,attrs))
    return sorted(result)
footprints={fields(fp,'property')[0][2]:fp for fp in fields(board,'footprint')}
assert len(footprints)==137
locations={}
holes=defaultdict(list)
for via in fields(board,'via'):
    holes[get(via,'net')].append(sub(via,'at')[:2])
rows=[]
for r,fp in sorted(footprints.items()):
    assert get(fp,'layer')=='F.Cu'
    x,y,*a=sub(fp,'at')
    theta=math.radians(-(a or [0])[0])
    for p in fields(fp,'pad'):
        u,v=sub(p,'at')[:2]
        pt=(x+u*math.cos(theta)-v*math.sin(theta),y+u*math.sin(theta)+v*math.cos(theta))
        locations[r,p[1]]=pt
        if str(p[2])=='thru_hole':holes[get(p,'net')].append(pt)
    part={x[1]:x[2] for x in fields(fp,'property')}
    folder,model=fp[1].split(':')
    base=root/'lib' if folder=='usbhub' else lib
    path=base/(folder+'.pretty')/(model+'.kicad_mod')
    comparison='missing'
    if path.exists():
        comparison='same' if shape(fp)==shape(sexpdata.loads(path.read_text())) else 'different'
    rows.append([r,values[r],part.get('MPN'),part.get('LCSC'),fp[1],len(shape(fp)),comparison,'DNP' if r in dnp else 'present'])
export('footprints.csv','ref value mpn lcsc footprint pads library_pad_comparison pcb_population',rows)
def nearest(pt,options):
    return round(min(math.dist(pt,q) for q in options),4)
rows=[]
for (r,p),n in sorted(nets.items()):
    if n!='GND' or not r.startswith(('U','C','D')) or (r,p)==('U1','69'): continue
    loc=locations[r,p]
    rows.append([r,p,values[r],*map(lambda a:round(a,4),loc),nearest(loc,holes['GND'])])
export('ground_access.csv','ref pad value x_mm y_mm nearest_GND_barrel_mm',rows)
rows=[]
for r in sorted(values):
    if not r.startswith('C') or nets.get((r,'2'))!='GND':continue
    rail=nets[r,'1']
    opts=[(math.dist(locations[r,'1'],locations[k]),'.'.join(k)) for k,v in nets.items() if v==rail and k[0].startswith(('U','J','L'))]
    if not opts:continue
    gap,ref=min(opts)
    rows.append([r,values[r],rail,ref,round(gap,4),nearest(locations[r,'2'],holes['GND']),'DNP' if r in dnp else 'present'])
export('bypass.csv','ref value net nearest_pin pad_distance_mm GND_barrel_mm population',rows)
rows=[]
for (r,p),n in sorted(nets.items()):
    if r not in ['J1','J3','J4','J5','J6'] or not (n.endswith(('_P','_N')) or '_CC' in n):continue
    caps=[k for k,v in nets.items() if v==n and k[0].startswith('C')]
    assert len(caps)==int('CTX' in n)
    source=nets[caps[0][0],'2'] if caps else n
    hub=[pin for (ref,pin),v in nets.items() if v==source and ref=='U1']
    assert len(hub)==1
    esd=[ref+'.'+pin for (ref,pin),v in nets.items() if ref.startswith('U') and ref!='U1' and v==n and pin in ('1','2','4','5')]
    assert len(esd)==1
    if caps: assert values[caps[0][0]]=='100nF'
    rows.append([r,p,n,esd[0],caps[0][0] if caps else '',source,hub[0]])
export('usb_paths.csv','connector pad port_net protected_pin series_cap hub_net U1_pad',rows)
