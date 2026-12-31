"""Generate two measured KiCad plan views. Use a non-interactive backend."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from shapely import box,union_all
from shapely.plotting import plot_polygon
with redirect_stdout(StringIO()):
    from returns import planes,routes,vias
colors={'GND':'#acdbc9','+5V':'#f6d79e','PC_VBUS':'#b8c5fa','/Ports/VBUS2':'#dfc4e7'}
fig,axes=plt.subplots(2,1,figsize=(10,7.8))
fig.subplots_adjust(top=.87,bottom=.15,hspace=.48)
for ax,(base,label) in zip(axes,[('/PC_D','J1   /   PC input'),('C2_D','J4   /   Downstream port 2')]):
    bounds=union_all([p for k in ('P','N') for p in routes[base+'_'+k,'B.Cu']]).bounds
    a,b,c,d=bounds
    x,y=(a+c)/2,(b+d)/2
    region=box(x-15,y-4.65,x+15,y+4.65)
    for (layer,net),shape in planes.items():
        if layer!='In2.Cu':continue
        clip=shape.intersection(region)
        if not clip.is_empty:
            plot_polygon(clip,ax,add_points=False,facecolor=colors.get(net,'#dadce2'),edgecolor='none')
    for k,color in [('P','#003b63'),('N','#b32239')]:
        for seg in routes[base+'_'+k,'B.Cu']:
            ax.plot(*seg.xy,color=color,lw=2.7,solid_capstyle='round')
        for q in vias[base+'_'+k]:
            ax.scatter(*q,s=46,color=color,edgecolor='white',zorder=5)
    ax.set(xlim=(x-15,x+15),ylim=(y+4.65,y-4.65),aspect='equal',ylabel='Y (mm)')
    ax.set_title(label,loc='left',fontsize=12,weight='bold')
    ax.tick_params(labelsize=8)
    for sp in ax.spines.values(): sp.set_visible(False)
axes[-1].set_xlabel('X (mm)')
fig.suptitle('USB 2.0 data traces cross power-plane boundaries',fontsize=16,weight='bold')
fig.text(.5,.925,'B.Cu centerlines over In2.Cu fills   /   top view   /   dots mark signal vias',ha='center')
fig.legend(handles=[Patch(facecolor=v,label=k.split('/')[-1]) for k,v in colors.items()]+[Line2D([],[],color=v,lw=3,label=k) for k,v in [('D+','#003b63'),('D−','#b32239')]],loc='lower center',ncol=6,frameon=False,bbox_to_anchor=(.5,.015))
fig.savefig((Path(__file__).resolve().parents[1]/'evidence/returns.png'),dpi=160)
