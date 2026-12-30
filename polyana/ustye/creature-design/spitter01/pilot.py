"""Sample moving surfaces, planted pads, and the exposed air gap before finishing."""
import sys,json,time
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import *
from mathutils.bvhtree import BVHTree
def tree(x,f):return BVHTree.FromPolygons(x.tolist(),f)
def hits(t,f):return [(i,j)for i,j in t.overlap(t) if i<j and not set(f[i]).intersection(f[j])]
def check(s,rig,parts,obs,path,whole=False):
    pf={p.name:p.f for p in parts};ref={p.name:p.v for p in parts}
    base=ref['Body'][:,2]<.1
    stats={}
    tic=time.time()
    for name,length in LENGTHS.items():
        events=[];pos=[]
        checks=range(0,length+1) if whole else sorted(set(list(range(0,length,12))+[length]+([75,90,93,105,114] if name.startswith('Spit')else [])))
        for f in checks:
            if whole:s.frame_set(f+1)
            else:set_pose(rig,pose(name,f))
            bpy.context.view_layer.update()
            g=bpy.context.evaluated_depsgraph_get()
            mesh={k:evaluated(ob,g) for k,ob in obs.items()}
            t={k:tree(mesh[k],pf[k])for k in mesh}
            current={}
            for k in mesh:
                if k=='Body' or k.startswith('Bellows'):
                    h=hits(t[k],pf[k])
                    if h:current[k]=[len(h),h[0]]
            for side in ('L','R'):
                k='Bellows.'+side
                for other in ['Body','Hood.'+side,'Hood.'+('R' if side=='L' else 'L')]:
                    h=t[k].overlap(t[other])
                    if h:current[k+'/'+other]=[len(h),h[0]]
            if current:events.append([f,current])
            xyz=np.vstack(list(mesh.values()))
            drift=np.max(np.linalg.norm(mesh['Body'][base]-ref['Body'][base],axis=1))
            p,d=muzzle(rig)
            pos.append([f,*xyz.min(axis=0),*xyz.max(axis=0),*p,*d,drift,
                np.linalg.norm(mesh['Bellows.L'][-2]-sac_frame(1)[0])])
        stats[name]=dict(errors=events,poses=pos)
        print(name,len(events),'/',len(pos),events[:1], 'zmax, width, muzzle', [round(float(z),3) for z in [pos[0][6],pos[0][4]-pos[0][1],*pos[0][7:10]]], 'bag',round(max(i[-1] for i in pos),3),'->',round(min(i[-1]for i in pos),3),flush=True)
    (path/'pilot.json').write_text(json.dumps(stats,default=float))
    print('seconds',time.time()-tic)
def run():
    args=sys.argv[sys.argv.index('--')+1:]
    root=Path(args[0]);path=root/args[1];path.mkdir(exist_ok=False)
    s,r,parts,o=assemble(root,True)
    check(s,r,parts,o,path)
    # A positive control: push the left inflated bladder into the central shaft.
    set_pose(r,pose('Spit',90));bpy.context.view_layer.update()
    g=bpy.context.evaluated_depsgraph_get()
    body=tree(evaluated(o['Body'],g),parts[0].f)
    b=next(p for p in parts if p.name=='Bellows.L')
    shift=tree(evaluated(o[b.name],g)-.19*X,b.f)
    assert len(body.overlap(shift))>0
    print('Pushed bag',len(body.overlap(shift)))
if __name__=='__main__':run()
