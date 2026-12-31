"""Use repository check functions on existing STEP solids without regenerating CAD."""
from pathlib import Path
import sys
folder=Path(__file__).resolve().parents[3]/'hub-ch634x/enclosure'
sys.path.insert(0,str(folder))
import enclosure as e
import build123d
print("build123d",build123d.__version__)
print("board thickness",e.PCB_T,"holes",e.HOLES,"model boxes",len(e.boxes()))
assert len(e.boxes())==129, "Model coverage changed"
total=0
for jack in (False,True):
    name='hub-ch634x'+('-jack' if jack else '')
    base,lid=[e.import_step(folder/(name+'-'+p+'.step')) for p in ('base','lid')]
    print(name, 'bounds',base.bounding_box(),lid.bounding_box())
    print('volume mm3',round(base.volume,2),round(lid.volume,2))
    print("minimum USB connector to base/lid distances in mm")
    for r,model in e.connectors(jack):
        print(r,round(model.distance_to(base),4),round(model.distance_to(lid),4))
    problems=e.check(base,lid,jack,0,1)
    total+=problems
    print('reported problems',problems)
if total:
    raise SystemExit(f"{total} enclosure problems")
