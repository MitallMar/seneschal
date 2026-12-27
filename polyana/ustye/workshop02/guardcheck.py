"""Visual guard, a rigid shoulder turn at frame zero. No combat simulation."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from base02 import *
from reading import Actor
import numpy as np
from coverage02 import pose

def guard(g,angle):
    p=g.pose('Watch',[0])[0]
    idx=g.names['UpperArm.L']
    origin=p[idx,:3,3].copy()
    a=np.deg2rad(angle)
    c,s=np.cos(a),np.sin(a)
    r=np.eye(4)
    r[:2,:2]=[[c,-s],[s,c]]
    r[:3,3]=origin-r[:3,:3]@origin
    pending=[idx,g.names['ShieldHook']]
    while pending:
        j=pending.pop()
        p[j]=r@p[j]
        pending+=g.nodes[j].get('children',[])
    return p

def clear_hammer(g,p,angle):
    if not angle:return p
    idx=g.names['UpperArm.R']
    org=p[idx,:3,3].copy()
    a=np.deg2rad(angle)
    c,s=np.cos(a),np.sin(a)
    r=np.eye(4)
    r[:2,:2]=[[c,-s],[s,c]]
    r[:3,3]=org-r[:3,:3]@org
    pending=[idx,g.names['MaulHook']]
    while pending:
        j=pending.pop()
        p[j]=r@p[j]
        pending+=g.nodes[j].get('children',[])
    return p

def check(folder):
    from wear import mounted,tree
    spec=read(folder/'input.json')
    out={}
    for b in CODES:
        for tag in ('detail','lod'):
            a=Actor(ROOM/b/(tag+'.glb'))
            require(a.g.sha==spec['actors'][b][tag],'wrong figure')
            v=spec['items'][b][tag]
            sh=mounted(v['code'],Path(v['file']))
            require(sh.sha==v['sha'],'wrong file')
            world=clear_hammer(a.g,guard(a.g,v['angle']),v.get('right',0))
            hook=world[a.g.names['ShieldHook']]
            transforms=np.linalg.inv(hook)@world@a.ibm
            state={}
            for name,obj in a.items.items():
                if name.startswith('EQ18') or name=='E11':continue
                xyz=obj.pose(transforms)
                lo,hi=sh.bounds
                if np.any(xyz.min(0)>hi) or np.any(xyz.max(0)<lo):
                    continue
                count=len(sh.bvh.overlap(tree(xyz,obj.f)))
                if count:state[name]=count
            out[b+'/'+tag]=dict(degrees=v['angle'],crossings=state)
            if state:print('COLLISION',b,tag,state,flush=True)
    save(folder/'guard.json',out)
    print('GUARD_DONE',len(out),flush=True)

if __name__=='__main__':check(Path(sys.argv[-1]))
