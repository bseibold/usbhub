"""Lossless odd-mode microstrip screen using a nonuniform finite-volume mesh.
Half of a symmetrical pair. PEC ground and odd symmetry wall, open edges
approximated by zero normal derivative. Lengths in mm, capacitance in F/m.
"""
import csv
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from scipy.constants import c,epsilon_0

def grid(edge,step,extent):
    pts=[0.]
    for stop in edge:
        pts.extend(np.linspace(pts[-1],stop,int(np.ceil((stop-pts[-1])/step))+1)[1:])
    while pts[-1]<extent:
        pts.append(pts[-1]+step)
        step*=1.08
    return np.array(pts)

def capacitance(w,g,h,er,step,extent):
    x=grid([g/2,g/2+w],step,extent)
    y=grid([h,h+.035],step,extent)
    dx,dy=np.diff(x),np.diff(y)
    weights=lambda a: (np.r_[0,a]+np.r_[a,0])/2
    diel=np.where(y[1:]<=h,er,1.)
    gx=weights(dy*diel)[:,None]/dx[None,:]
    gy=weights(dx)[None,:]*(diel/dy)[:,None]
    ids=np.arange(len(x)*len(y)).reshape(len(y),len(x))
    i=np.r_[ids[:,:-1].ravel(),ids[:-1,:].ravel()]
    j=np.r_[ids[:,1:].ravel(),ids[1:,:].ravel()]
    a=np.r_[gx.ravel(),gy.ravel()]
    mat=coo_matrix((np.r_[a,a,-a,-a],(np.r_[i,j,i,j],np.r_[i,j,j,i])),shape=(ids.size,ids.size)).tocsr()
    strip=((y[:,None]>=h)&(y[:,None]<=h+.035)&(x[None,:]>=g/2)&(x[None,:]<=g/2+w))
    free=~strip
    free[0,:]=False
    free[:,0]=False
    free=free.ravel()
    v=strip.ravel().astype(float)
    v[free]=spsolve(mat[free][:,free],-(mat@v)[free])
    q=mat@v
    if abs(q[strip.ravel()].sum()-v@q)>1e-7: raise ArithmeticError('energy mismatch')
    return epsilon_0*(v@q)

def solve(w,g,h,er,step,extent):
    air=capacitance(w,g,h,1.,step,extent)
    loaded=capacitance(w,g,h,er,step,extent)
    if not 1 < loaded/air < er: raise ArithmeticError('effective permittivity')
    return (w,g,h,er,step,extent,round(loaded/air,4),round(2/(c*np.sqrt(air*loaded)),3))
if __name__=='__main__':
    cases=[(.24,.15,.2104,4.4,s,e) for s,e in [(.01,3),(.005,3),(.0025,3),(.0025,6)]]
    cases += [(w,g,h,er,.005,3) for w,g,h,er in [
        (.20,.15,.2104,4.4),(.15,.15,.2104,4.4),(.24,.10,.2104,4.4),
        (.24,.20,.2104,4.4),(.24,.15,.19,4.4),(.24,.15,.23,4.4),
        (.24,.15,.2104,4.1),(.24,.15,.2104,4.7)]]
    results=[solve(*case) for case in cases]
    with (Path(__file__).resolve().parents[1]/'evidence/impedance.csv').open('w',newline='') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow('width_mm gap_mm height_mm Dk mesh_mm extent_mm effective_Dk differential_ohm'.split())
        out.writerows(results)
    print(results[:4])
