"""Independent hand and neighbour check, run with Blender in the background."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from bridge import HERE, ROOM, BODIES, FAMILY, save, read, require
import numpy as np
from equipment.screen import Rigid,tree
from equipment.rig import points
sys.path.insert(0,str(HERE.parent/'outfit01'))
from reading import Actor

def mounted(code,path):
    shield=Rigid(path)
    root=path.parent.parent if path.parent.name=='coat' else path.parent
    r=read(root/'recipe.json')
    require(r['code']==code,'wrong shield')
    angle=np.deg2rad(r.get('cant',0))
    co,si=np.cos(angle),np.sin(angle)
    shield.vertices=shield.vertices@np.array([[co,0,-si],[0,1,0],[si,0,co]])
    shield.bvh=tree(shield.vertices,shield.faces)
    shield.bounds=span(shield.vertices)
    return shield

def span(v):
    return v.min(0),v.max(0)

def audit(body,tag,shields,step,probe):
    actor=Actor(ROOM/body/(tag+'.glb'))
    g=actor.g
    groups=[k for k in actor.items if not k.startswith('EQ18') and k!='E11']
    shared={'actor_sha':g.sha, 'meshes':groups, 'motions':{}}
    index=g.names['ShieldHook']
    # One BVH for each rigid shield. Express *all* other surfaces in the moving shield frame.
    for clip in ['Watch','Grasp']:
        frames=np.arange(0,round(g.duration(clip)*60)+.01,step)
        world=g.pose(clip,frames/60)
        inv=np.linalg.inv(world[:,index])
        skin=(inv[:,None]@world)@actor.ibm
        rec=shared['motions'][clip]={'samples':len(frames),'step':step,'shields':{}}
        for c,sh in shields.items():
            rec['shields'][c]={'sha':sh.sha,'crossings':{},'control':0,
                               'closest_grip_mm':100., 'worst_grip_mm':0.}
        # Quick rejection is conservative. Skinned surfaces are evaluated per sample.
        for f,mat in zip(frames,skin):
            for name in groups:
                if probe and name not in ('EQ13.L','E31','E39','E18.L','E18.R','EQ13.R','E16'):
                    continue
                part=actor.items[name]
                v=part.pose(mat)
                a,b=span(v)
                other=None
                for c,sh in shields.items():
                    lo,hi=sh.bounds
                    if np.any(b<lo) or np.any(a>hi):
                        continue
                    test=rec['shields'][c]
                    if other is None:
                        other=tree(v,part.f)
                    hit=sh.bvh.overlap(other)
                    if hit:
                        data=test['crossings'].setdefault(name,{'count':0,'first':float(f),'max':0})
                        data['last']=float(f)
                        data['count']+=1
                        if len(hit)>data['max']:
                            data['max']=len(hit)
                            data['worst']=float(f)
                            data['parts']=sorted(set(sh.names[it[0]] for it in hit))
                            data['at_mm']=np.round(sh.vertices[sh.faces[hit[0][0]]].mean(0),1).tolist()
                    if name=='EQ13.L':
                        if f==frames[len(frames)//2]:
                            # Deliberately push the handle through the glove, same axes and sign pair for both LODs.
                            test['control']=max(len(sh.bvh.overlap(tree(v+np.array([delta,0,0]),part.f)))
                                                for delta in (-24.,24.))
                            require(test['control']>0, 'missed displaced grip')
                        if clip=='Watch' and f%8==0 or clip=='Grasp' and f==60:
                            # Distance from glove vertices to the surface of the shaft (excluding stops).
                            inside=v[(abs(v[:,2])<65) & ((v[:,0]**2+v[:,1]**2)<32**2)]
                            d=min(sh.bvh.find_nearest(t)[3] for t in inside)
                            test['closest_grip_mm']=round(min(d,test['closest_grip_mm']),4)
                            test['worst_grip_mm']=round(max(d,test['worst_grip_mm']),4)
        print(body,tag,clip,len(frames),{k:t['crossings'] for k,t in rec['shields'].items()
                                         if t['crossings']},flush=True)
    return shared

if __name__=='__main__':
    source,dest,*args=sys.argv[sys.argv.index('--')+1:]
    probe='--probe' in args
    raw='--raw' in args
    data={}
    for tag,suf in [('lod','_lod'),('detail','')]:
        files={c:Path(source)/c/(('raw' if raw else 'coat/steel')+suf+'.glb') for c in FAMILY}
        shields={c:mounted(c,p) for c,p in files.items() if p.is_file()}
        require(shields and (probe or len(shields)==3),'absent shield')
        for body in BODIES:
            if '--orc' in args and body!='orc_m':continue
            data[body+'/'+tag]=audit(body,tag,shields,10 if probe else .5,probe)
    save(dest,data)
    print('SHIELD_WEAR_OK',flush=True)
