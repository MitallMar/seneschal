"""Audit assembled geometry and the saved controls inside Blender 5.2."""
from pathlib import Path
import sys,json,time
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pilot import *
import itertools,hashlib
from collections import Counter
def islands(parts):
    blocks={}
    for p in parts:
        if p.name not in ('Gums','Teeth','Horn','RootHorn'):continue
        # All patches are independent surface grids, indexed in construction order.
        groups=[];ids={};labels=[];edges=Counter()
        for i,face in enumerate(p.f):
            assigned={ids[v] for v in face if v in ids}
            assert len(assigned)<=1
            if not assigned:groups.append(i)
            index=next(iter(assigned)) if assigned else len(groups)-1
            labels.append(index)
            for v in face:ids[v]=index
            edges.update(tuple(sorted((a,b)))for a,b in zip(face,face[1:]+face[:1]))
        ends=sorted({v for e,count in edges.items() if count==1 for v in e})
        assert len(groups)==dict(Horn=11,RootHorn=5,Teeth=84,Gums=12)[p.name]
        blocks[p.name]=(labels,len(groups),ends)
    return blocks
# Embedded components intersect only their roots. All other pairs are checked.
def joined(a,b):
    if 'Body' in (a,b) and not a.startswith('Bellows') and not b.startswith('Bellows'):return True
    if {a,b}=={'Gums','Teeth'}:return True
    return False
def pair_key(a,b):return a+' / '+b
def check_scene(s,rig,parts,o,out,all_frames=False):
    pf={p.name:p.f for p in parts}
    ref={p.name:p.v for p in parts}
    collision_pairs=[(a,b)for a,b in itertools.combinations(pf,2) if not joined(a,b)]
    features=[i for i in o if i.startswith('Bellows')]
    groups=islands(parts)
    masks=ref['Body'][:,2]<.1
    expect={};known={}
    history=[]
    # Stable triangles for the closest support points.
    for p in parts:
        known['basis_'+p.name]=p.v.astype('f')
        if p.shapes:
            for k,v in p.shapes.items():known['shape_'+p.name+'_'+k]=v.astype('f')
    tic=time.time()
    for name,length in LENGTHS.items():
        stats=[];errors=[];maxweight=0.;edge=-1.;slip=0.
        frames=range(length+1) if all_frames else sorted(set([0,length]+list(range(0,length,8))+
                          ([13,75,90,98,105,123,150]if name.startswith('Spit')else [])))
        if all_frames:activate(rig,name)
        for f in frames:
            if all_frames:s.frame_set(f+1)
            else:set_pose(rig,pose(name,f))
            bpy.context.view_layer.update()
            g=bpy.context.evaluated_depsgraph_get()
            mesh={k:evaluated(ob,g) for k,ob in o.items()}
            t={k:tree(mesh[k],pf[k])for k in mesh}
            current={}
            for k,(labels,num,ends) in groups.items():
                connected={labels[i] for i,j in t[k].overlap(t['Body'])}
                if len(connected)!=num:current[k+' attachment']=sorted(set(range(num))-connected)
                if k in ('Horn','RootHorn'):
                    for i in ends:
                        vert=Vector(mesh[k][i])
                        xyz,nrm,ix,dist=t['Body'].find_nearest(vert)
                        edge=max(edge,(vert-xyz).dot(nrm))
            for k in mesh:
                if k not in ('Teeth','Gums','Hood.L','Hood.R','RootHorn') or f==0:
                    h=hits(t[k],pf[k])
                    if h:current[k]=[len(h),h[0]]
            for a,b in collision_pairs:
                h=t[a].overlap(t[b])
                if h:current[pair_key(a,b)]=[len(h),h[0]]
            if current:errors.append([f,current])
            x,y,z=np.vstack(list(mesh.values())).T
            slip=max(slip,float(np.linalg.norm(mesh['Body'][masks]-ref['Body'][masks],axis=1).max()))
            p,d=muzzle(rig)
            vals=[]
            for key in features:
                sk=o[key].data.shape_keys
                vals.append([sk.key_blocks[k].value for k in MORPHS])
                expected=pose(name,f)[key[-1]]
                maxweight=max(maxweight,float(np.max(abs(np.array(vals[-1])-expected))))
            stats.append([f,float(z.min()),float(z.max()),float(x.max()-x.min()),*p,*d,*sum(vals,[])])
            if all_frames:
                for k,v in mesh.items():expect.setdefault(k,[]).append(v.astype('f'))
        summary=np.array(stats)
        a=summary[0]
        if all_frames:
            np.savez(out/(name+'.npz'),**{k:np.array(v) for k,v in expect.items()})
            expect={}
        history.append(dict(clip=name,wall_seconds=time.time()-tic,slip=slip,drive_error=maxweight,edge=edge,
             errors=errors,poses=stats))
        print(name,len(stats),'flags',len(errors),errors[:1],'weight',round(maxweight,6),
              'base',round(slip,7),'rest',np.round(a[1:4],4),'z',round(float(summary[:,2].max()),4),
              'time',round(time.time()-tic,1),flush=True)
    (out/'contacts.json').write_text(json.dumps(history,default=float))
    # Positive controls at a known stroke. Keep the rig unmodified.
    key='Bellows.L'
    q=tree(mesh[key]-.19*X,pf[key])
    assert len(q.overlap(t['Body']))>0
    np.savez(out/'basis.npz',**known)
    print('positive contact',len(q.overlap(t['Body'])),flush=True)
def main():
    args=sys.argv[sys.argv.index('--')+1:]
    root=Path(args[0]);out=root/args[1]
    if len(args)==2:
        out.mkdir(exist_ok=False)
        s,rig,parts,o=assemble(root,False)
        check_scene(s,rig,parts,o,out)
    else:
        folder=out/'verify';folder.mkdir(exist_ok=False)
        s=bpy.context.scene
        rig=bpy.data.objects['Spitter']
        parts=anatomy(root.parent/'Bellows01'/'P17'/'solution.npz',False,bool(rig.get('Lite',False)))
        o={p.name:bpy.data.objects[p.name]for p in parts}
        check_scene(s,rig,parts,o,folder,True)
if __name__=='__main__':main()
