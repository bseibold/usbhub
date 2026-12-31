"""Nearest same-layer edge distance for each routed USB pair, excluding pads and vias."""
import contextlib,io,csv
from pathlib import Path
from collections import defaultdict
from shapely import LineString, union_all
from shapely.ops import nearest_points
with contextlib.redirect_stdout(io.StringIO()):
    from pairs import board,fields,pair_key
shapes=defaultdict(list)
for s in fields(board,'segment'):
    n=fields(s,'net')[0][1]
    l=fields(s,'layer')[0][1]
    if n.endswith(('_N','_P')):
        line=LineString([fields(s,k)[0][1:3] for k in ('start','end')])
        shapes[pair_key(n),l].append(line.buffer(fields(s,'width')[0][1]/2,quad_segs=32))
union={k:union_all(v) for k,v in shapes.items()}
rows=[]
for (n,l),a in sorted(union.items()):
    if not n.endswith('_P'):continue
    b=union[n[:-1]+'N',l]
    p,q=nearest_points(a,b)
    distance,other,side=min((u.distance(v),key,sign) for sign,u in [('P',a),('N',b)] for (key,layer),v in union.items() if layer==l and key[:-2]!=n[:-2])
    rows.append([n[:-2],l,round(p.distance(q),4),round(p.x,4),round(p.y,4),other,side,round(distance,4)])
with (Path(__file__).resolve().parents[1]/'evidence/spacing.csv').open('w',newline='') as stream:
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow('pair layer min_pair_gap_mm P_x P_y other_net nearest_side min_other_gap_mm'.split())
    writer.writerows(rows)
