"""Reproducible Phase 1 sensitivity screens. Assumptions are in ENVIRONMENT.md."""
from pathlib import Path
import math,csv,contextlib,io
from itertools import product
from scipy.optimize import brentq
from shapely import LineString,union_all
with contextlib.redirect_stdout(io.StringIO()):
    from check_architecture import board,fields,nets
here=Path(__file__).resolve().parents[1]/'evidence'
def get(x,key):
    return fields(x,key)[0][1]
def write(name,head,rows):
    with (here/name).open('w',newline='') as fh:
        writer=csv.writer(fh,lineterminator='\n')
        writer.writerow(head.split())
        writer.writerows(rows)

def heat_balance(t,a,area,h,eps):
    return area*(h*(t-a)+eps*5.670374419e-8*((t+273.15)**4-(a+273.15)**4))

rows=[]
for case,loads in [('four_equal',[.456]*4),('C_heavy',[.108,1.5,.108,.108])]:
    assert math.isclose(sum(loads)+.176,2)
    for ambient,h,faces in product([25,40],[3,8],['all','top_sides']):
        x,y,z=.064,.0658,.0165412
        area=(2 if faces=='all' else 1)*x*y+2*z*(x+y)
        u1=.176*5
        u5=.050*2**2
        u6=.055*2**2
        ports=sum(i*i*.110 for i in loads)
        loss=u1+u5+u6+ports
        temp=brentq(lambda t:heat_balance(t,ambient,area,h,.85)-loss,ambient,200)
        assert abs(heat_balance(temp,ambient,area,h,.85)-loss)<1e-8
        rows.append([case,ambient,h,faces,round(area,6),u1,u5,u6,round(ports,4),round(loss,4),round(temp,2),round(53-temp,2)])
write('thermal.csv','case ambient_C h_W_m2K area_case area_m2 U1_W U5_W U6_W switches_W subtotal_W shell_C HDT_minus_shell_K',rows)

def route(s):
    return LineString([fields(s,k)[0][1:3] for k in ('start','end')])
segs=fields(board,'segment')
rows=[]
for n in ['/VSW','/XI','/XO','/~{RESET}','/Power/MUX_PR1','/Power/CHG_FB']:
    tracks=[s for s in segs if get(s,'net')==n]
    for layer in sorted({get(s,'layer') for s in tracks}):
        subset=[s for s in tracks if get(s,'layer')==layer]
        shape=union_all([route(s).buffer(get(s,'width')/2) for s in subset])
        usb=[s for s in segs if get(s,'layer')==layer and get(s,'net').endswith(('_P','_N'))]
        gap,other=min((shape.distance(route(s))-get(s,'width')/2,get(s,'net')) for s in usb)
        rows.append([n,layer,round(union_all([route(s) for s in subset]).length,4),
                     min(get(s,'width') for s in subset),sum(get(v,'net')==n for v in fields(board,'via')),other,round(gap,4)])
write('emc_routes.csv','net layer unique_length_mm min_width_mm net_vias closest_USB_segment_net gap_mm',rows)
assert all(nets['J'+str(i),'SH']=='GND' for i in range(1,7))
assert {ref for (ref,p),n in nets.items() if n.startswith('/Power/CHG_CC')}=={'J2','R5','R6'}
print('thermal and EMC screens complete')
