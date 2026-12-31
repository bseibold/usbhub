"""Compare pad geometry in the eight DRC warnings to local KiCad libraries."""
from pathlib import Path
import os,json,sexpdata
from contextlib import redirect_stdout
from io import StringIO
with redirect_stdout(StringIO()):
    from check_architecture import board,fields
base=Path(os.environ["KICAD10_FOOTPRINT_DIR"])
drc=json.loads((Path(__file__).resolve().parents[1]/'evidence/drc.json').read_text())
refs={v['items'][0]['description'].split()[-1] for v in drc['violations'] if v['type']=='lib_footprint_mismatch'}
def norm(fp):
    rotation=(fields(fp,'at') or [[None,0,0]])[0][3:] or [0]
    pads={}
    for p in fields(fp,'pad'):
        if p[1] in pads:
            raise ValueError("duplicate pad")
        loc=fields(p,'at')[0]
        angle=((loc[3:] or [0])[0]-rotation[0])%360
        attrs=sorted(sexpdata.dumps(x) for x in p[4:] if str(x[0]) not in ('at','net','uuid','pinfunction','pintype'))
        pads[p[1]]=(str(p[2]),str(p[3]),loc[1:3],angle,attrs)
    return pads
for fp in fields(board,'footprint'):
    ref=fields(fp,'property')[0][2]
    if ref not in refs:continue
    refs.remove(ref)
    lib,key=fp[1].split(':')
    original=sexpdata.loads((base/(lib+'.pretty')/(key+'.kicad_mod')).read_text())
    actual,expected=norm(fp),norm(original)
    print(ref,key,len(actual),'pads', 'differences:',[pin for pin in actual.keys()|expected.keys() if actual.get(pin)!=expected.get(pin)])
    if ref in ('U3','U6'):
        print('Pad 1 embedded / library:',actual['1'],expected['1'])
if refs:raise ValueError(refs)

# TI SLVSD85B section 5. NC lands are independent, so each active IO
# needs a continuous copper path to the opposing routing-only land.
from math import radians,cos,sin
from shapely import LineString,Point,union_all
from collections import defaultdict
traces=defaultdict(list)
for seg in fields(board,'segment'):
    if fields(seg,'layer')[0][1]=='F.Cu':
        traces[fields(seg,'net')[0][1]].append(LineString([fields(seg,k)[0][1:3] for k in ('start','end')]).buffer(fields(seg,'width')[0][1]/2))
count=0
for fp in fields(board,'footprint'):
    if fp[1]!='Package_SON:USON-10_2.5x1.0mm_P0.5mm':continue
    place=fields(fp,'at')[0]
    x,y=place[1:3]
    a=radians(-place[3] if len(place)>3 else 0)
    pads={int(p[1]):p for p in fields(fp,'pad')}
    def center(i):
        u,v=fields(pads[i],'at')[0][1:3]
        return Point(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a))
    def net(i):return fields(pads[i],'net')[0][1]
    if net(3)!='GND' or net(8)!='GND':raise ValueError('check grounds')
    for pin in (1,2,4,5):
        edge=LineString([center(pin),center(11-pin)])
        if net(pin)!=net(11-pin) or edge.difference(union_all(traces[net(pin)])).length>1e-5:
            print('Review flow-through copper',fields(fp,'property')[0][2],pin)
        else:count+=1
print('Full copper bridges across opposing pad centers:',count,'of 28')
