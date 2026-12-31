"""Read-only KiCad filled-zone projection. Optional argument points to a refilled copy."""
from collections import defaultdict
import csv
from math import dist
from pathlib import Path
import sys
import sexpdata
from shapely import LineString, Point, Polygon, union_all

def all_of(obj, key):
    return [v for v in obj if isinstance(v,list) and str(v[0])==key]

def field(obj,key):
    return all_of(obj,key)[0]

def get(obj,key):
    items=all_of(obj,key)
    return items[0][1] if items else None

default=Path(__file__).resolve().parents[3]/'hub-ch634x/hub-ch634x.kicad_pcb'
board=sexpdata.loads((Path(sys.argv[1]) if len(sys.argv)>1 else default).read_text())
ref={'F.Cu':'In1.Cu','B.Cu':'In2.Cu'}
if all_of(board,'arc') or any(get(s,'layer') not in ref for s in all_of(board,'segment')):
    raise ValueError('Recheck arcs and inner routing')
polys=defaultdict(list)
for z in all_of(board,'zone'):
    for fill in all_of(z,'filled_polygon'):
        layer=get(fill,'layer')
        if layer in ref.values():
            # KiCad bridges holes with zero-width slits. Reconstruct valid polygonal area.
            poly=Polygon([pt[1:3] for pt in all_of(field(fill,'pts'),'xy')]).buffer(0)
            if not poly.is_valid or poly.is_empty:
                raise ValueError('Invalid fill')
            polys[layer,get(z,'net')].append(poly)
planes={k:union_all(parts) for k,parts in polys.items()}
routes=defaultdict(list)
vias=defaultdict(list)
for v in all_of(board,'via'):
    if set(field(v,'layers')[1:]) != set(ref):
        raise ValueError('Unexpected blind or buried via')
    vias[get(v,'net')].append(tuple(field(v,'at')[1:3]))
for s in all_of(board,'segment'):
    net=get(s,'net')
    if net and net.endswith(('_P','_N')):
        routes[net,get(s,'layer')].append(LineString([field(s,k)[1:3] for k in ('start','end')]))
def connected(q):
    return all(planes[l,'GND'].distance(Point(q))<0.001 for l in ref.values())
stitches=[q for q in vias['GND'] if connected(q)]
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow(['net','layer','length_mm','outside_gnd_mm','outside_local_via_mask_mm','over_other_zone_mm','via_xy','nearest_ground_via_xy','distance_mm'])
def xy(q):
    return '/'.join(f'{v:.4f}' for v in q)
for (net,layer),parts in sorted(routes.items()):
    path=union_all(parts)
    plane=ref[layer]
    uncovered=path.difference(planes[plane,'GND'])
    remote=uncovered
    for q in vias[net]:
        remote=remote.difference(Point(q).buffer(.6))
    other=[]
    for (l,n),zone in planes.items():
        if l==plane and n!='GND':
            overlap=path.intersection(zone).length
            if overlap>.0005:
                other.append(f'{n}:{overlap:.4f}')
    out.writerow([net,layer,*[f'{g.length:.4f}' for g in (path,uncovered,remote)],' '.join(other),'','',''])
for net in sorted(vias):
    if net and net.endswith(('_P','_N')):
        for p in sorted(vias[net]):
            q=min(stitches,key=lambda pt:dist(p,pt))
            out.writerow([net,'via','','','','',xy(p),xy(q),f'{dist(p,q):.4f}'])
