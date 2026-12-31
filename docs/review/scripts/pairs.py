"""Planar segment inventory, not pad-to-pad delay. Run with the repository .venv."""
from contextlib import redirect_stdout
from io import StringIO
from shapely import LineString, union_all
from collections import defaultdict
with redirect_stdout(StringIO()):
    from check_architecture import board, fields, nets
def pair_key(name):
    return name.split('/')[-1].replace('_CTX','_TX')
for (ref,pin), name in nets.items():
    if ref.startswith('C') and '_CTX' in name:
        other = nets[ref,'2' if pin=='1' else '1']
        if pair_key(other) != pair_key(name):
            raise ValueError((ref,name,other))
if fields(board,'arc'):
    raise ValueError("Add arc length support")
length, vias = defaultdict(float), defaultdict(int)
segments = defaultdict(list)
widths, layers = defaultdict(set), defaultdict(set)
for kind in ['segment','via']:
    for x in fields(board,kind):
        if not fields(x,'net'):
            continue
        key = pair_key(fields(x,'net')[0][1])
        if not key.endswith(('_P','_N')):
            continue
        if kind == 'via':
            vias[key]+=1
        else:
            segments[key,fields(x,'layer')[0][1]].append(LineString([fields(x,k)[0][1:3] for k in ('start','end')]))
            widths[key].add(fields(x,'width')[0][1])
            layers[key].add(fields(x,'layer')[0][1])
for (key,layer),parts in segments.items():
    length[key]+=union_all(parts).length
print('pair,P_mm,N_mm,delta_mm,P_vias,N_vias,widths_mm,layers')
for k in sorted({k[:-2] for k in length}):
    p,n=k+'_P',k+'_N'
    print(k,round(length[p],3),round(length[n],3),round(abs(length[p]-length[n]),3),vias[p],vias[n],
          '/'.join(map(str,sorted(widths[p]|widths[n]))),'/'.join(sorted(layers[p]|layers[n])),sep=',')
