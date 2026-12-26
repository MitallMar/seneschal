"""Measure two limbs in a common wrist frame. Profile units in mm, not normalised stature."""
import sys,json,math
from pathlib import Path
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from anatomy import DATA,Person,SIDES,frame
def sample(person,p,f,s,n=144):
    sh,e,w=person.arm(s)
    m=np.array(frame(w,e,s))
    v=(p-np.array(w))@m
    l=(e-w).length
    region=(np.linalg.norm(v[:,:2],axis=1)<.53*l)&(v[:,2]>-.2*l)&(v[:,2]<1.1*l)
    faces=f[region[f].any(axis=1)]
    tree=BVHTree.FromPolygons(v.tolist(),faces.tolist(),all_triangles=True)
    data=[]
    for z in np.linspace(.035,.845,55)*l:
        row=[]
        for t in range(n):
            angle=math.tau*t/n
            ray=V((math.sin(angle),-math.cos(angle),0))
            hit=tree.ray_cast(V((0,0,z)),ray,.49*l)
            row.append(hit[3] if hit[0]!=None else np.nan)
        data.append(row)
    return np.array(data)
def envelope(person,p,f):
    both=np.asarray([sample(person,p,f,s) for s in SIDES])
    missing=np.isnan(both)
    if np.any(missing):
        for limb in both:
            for row in limb:
                good=np.where(np.isfinite(row))[0]
                if len(good)<.9*len(row):raise ValueError((person.name,len(good)))
                row[:]=np.interp(np.arange(len(row)),good,row[good],period=len(row))
    outer=both.max(0)
    # A firm strap bridges small creases. Smooth around and along the arm,
    # retaining the outer envelope. Do not average away local protrusions.
    smooth=outer.copy()
    for _ in range(18):
        avg=(np.roll(smooth,1,1)+np.roll(smooth,-1,1))*.5
        smooth=np.maximum(outer,.5*avg+.5*smooth)
    smooth=np.maximum(outer,(smooth+np.roll(smooth,1,0)+np.roll(smooth,-1,0))/3)
    l=(person.arm(1)[1]-person.arm(1)[2]).length
    u=np.linspace(.035,.845,55)
    rad=smooth[2:51:4,: :4]
    # Compact periodic table for Sculta. 13 transverse rings from 6.5 to 78.5 percent.
    a=np.linspace(0,math.tau,144,endpoint=False)
    pts=both[:,:,:,None]*np.column_stack([np.sin(a),-np.cos(a)])
    perimeter=np.linalg.norm(pts-np.roll(pts,1,2),axis=-1).sum(axis=2)
    return dict(name=person.name,arm=round(l,3),stations=(u[2:51:4]*l).round(3).tolist(),
        radii=rad.round(2).tolist(),missing=missing.sum(axis=(1,2)).tolist(),
        circumference=perimeter[:,[6,20,31,42]].round(1).tolist(),
        minmax=np.stack([both.min(axis=2),both.max(axis=2)],axis=-1)[:,[6,20,31,42]].round(1).tolist(),
        delta=round(float(abs(both[0]-both[1]).max()),2)),both
def run(w):
    out=w/'tape';out.mkdir(exist_ok=True)
    for k in DATA:
        d=np.load(w/'study'/(k+'.npz'))
        person=Person(k)
        assert abs(person.h-float(d['height']))<.03
        profile,both=envelope(person,d['p'],d['f'])
        (out/(k+'.json')).write_text(json.dumps(profile,indent=1),encoding='utf8')
        np.save(out/(k+'.npy'),both)
        (out/(k+'_bind.json')).write_text(json.dumps(person.spec(),indent=1),encoding='utf8')
        print("BR_TAPE",k,profile['arm'],profile['circumference'][0],profile['minmax'][0],profile['missing'],profile['delta'])
if __name__=='__main__':run(Path(sys.argv[-1]))
