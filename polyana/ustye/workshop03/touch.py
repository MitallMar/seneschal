"""Background Blender verification. Read back real GLB triangles including worn pieces."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from roots import *
from carry import *
from equipment.screen import tree


def groups(path):
    g=Glb(path)
    out={}
    for m in g.j['meshes']:
        vv=[];ff=[];n=0
        for t in m['primitives']:
            v=g.arr(t['attributes']['POSITION'])@YUP.T*1000
            f=g.arr(t['indices']).reshape(-1,3)
            ff.append(f+n)
            vv.append(v)
            n+=len(v)
        out[m['name']]=(np.vstack(vv),np.vstack(ff))
    return out

from traces import Motion

def bounds(v):
    return v.min(0),v.max(0)
def overlaps(a,b):
    return not (np.any(a[0]>b[1]) or np.any(a[1]<b[0]))
def proof(src,trace,code,tag,step=1):
    gear={k:Motion(src,trace,code,k,tag) for k in ('twin','grip')}
    m=gear['grip']
    count=len(m.p)
    a=m.a
    # Merge only data verified identical across the two mounting choices.
    require(np.max(abs(m.board-gear['twin'].board))<1e-6,'different panel motion')
    fixed={'EQ13.L','E18.L'}
    for part in set(m.layers)-{'EQ13.L'}:
        for i,ids,_ in a.items[part].groups:
            if not np.any(np.isin(ids,a.items[part].f)):continue
            require(np.max(np.abs(m.skin[:,i]-gear['twin'].skin[:,i]))<1e-6,'unshared motion '+part)
    obj=groups(src/'panel.glb')
    connections={}
    controls={}
    near={}
    for name,motion in gear.items():
        comp=groups(src/(name+'.glb'))
        for k,t in comp.items():
            if k in obj and not all(np.array_equal(x,y) for x,y in zip(t,obj[k])):
                require(k=='Lining','unshared geometry '+k)
                obj['LiningTwin']=obj[k]
            obj[k]=t
        expected=['Elbow']+(['Wrist'] if name=='twin' else ['Bridge'])
        links=[('Pleten','Lining')]+[(k,h) for k in expected for h in ('Pleten','Lining')]
        if name=='grip':links.append(('Palm','Bridge'))
        for k,h in links:
            key=k+'-'+h
            if key in connections:continue
            require(tree(*obj[k]).overlap(tree(*obj[h])),'floating '+key)
            connections[key]=True
        require(not tree(motion.xyz('E18.L',0),a.items['E18.L'].f).overlap(
                tree(motion.xyz('EQ13.L',0),a.items['EQ13.L'].f)),'glove intersects plate')
        for part in sorted(fixed):
            v=motion.xyz(part,0)
            faces=a.items[part].f
            b=tree(v,faces)
            for k,(pts,tri) in {**comp,'Pleten':obj['Pleten']}.items():
                t=tree(pts,tri)
                if not overlaps(bounds(v),bounds(pts)):continue
                require(not b.overlap(t),part+' vs '+name+' '+k)
                if k in ['Elbow','Wrist','Palm']:
                    gap=min(t.find_nearest(x)[-1] for x in v[np.unique(faces)])
                    near[name+'/'+part+'-'+k]=round(float(gap),3)
                    require(gap>.25,'tight joint '+part+' '+k)
                    if k=='Elbow' and part=='E18.L' or k=='Palm' and part=='EQ13.L':
                        require(gap<4.5,'unseated '+part)
                        # Positive control. Translate a real point slightly through its closest face.
                        j=np.argmin([t.find_nearest(x)[-1] for x in v])
                        hit=t.find_nearest(v[j])
                        shift=(np.array(hit[0])-v[j])*1.9
                        require(tree(v+shift,faces).overlap(t),'blind test '+part)
                        controls[name+'/'+part+'-'+k]=True
        if name=='twin':
            require(min(g for k,g in near.items() if k.endswith('-Wrist'))<4.5,'wrist strap too wide')
    checks={k:tree(*t) for k,t in obj.items()}
    box={k:bounds(t[0]) for k,t in obj.items()}
    # AABB broad phase using each bone's actual bound vertices. Crossings in board space.
    use={}
    for k in set(m.layers)-fixed:
        part=a.items[k]
        used=np.zeros(len(part.v),bool)
        used[part.f]=True
        corners=[]
        for i,ids,_ in part.groups:
            u=part.v[ids[used[ids]]]
            if not len(u):continue
            low,high=bounds(u)
            v=np.array(np.meshgrid(*zip(low,high))).reshape(3,-1).T
            trans=m.bindings.get(k,{}).get(i,m.skin[:,i])
            corners.append(v@trans[:,:3,:3].transpose(0,2,1)+trans[:,None,:3,3])
        allv=np.concatenate(corners,axis=1)
        low,high=allv.min(1),allv.max(1)
        use[k]={key:((low<=hi)&(high>=lo)).all(1) for key,(lo,hi) in box.items()}
    hits={}
    def test(k,h,b,c,j):
        n=len(b.overlap(c))
        if n:
            hit=hits.setdefault(k+'/'+h,dict(first=j,last=j,worst=j,max=0))
            hit['last']=j
            if n>hit['max']:hit.update(max=n,worst=j)
    visited=0
    visible={k:np.unique(a.items[k].f) for k in use}
    # Independent adjacent contacts not involving the board itself.
    pairs=[('E39.L','E37.L'),('E39.L','E37'),('E39.L','E39'),('E39.L','Harness'),('E18.L','E39'),('EQ13.L','E39'),('E31','EQ13.L'),('E31','E18.L')]
    always={e for p in pairs for e in p}
    for j in range(0,count,step):
        v={};bvh={};boxes={}
        def mesh(k):
            if k not in bvh:bvh[k]=tree(v[k],a.items[k].f)
            return bvh[k]
        for k in use.keys()|fixed:
            keys=[] if k in fixed else [z for z,w in use[k].items() if w[j]]
            if not keys and k not in always:continue
            v[k]=m.xyz(k,j)
            ids=visible.get(k)
            boxes[k]=bounds(v[k][ids] if ids is not None else v[k])
            for h in keys:
                if overlaps(boxes[k],box[h]):
                    test(k,h,mesh(k),checks[h],j)
                    visited+=1
        for k,h in pairs:
            if overlaps(boxes[k],boxes[h]):test(k,h,mesh(k),mesh(h),j)
        # Second hand pose may open the fingers. It is the only changing mesh across mounts.
        v['EQ13.L']=gear['twin'].xyz('EQ13.L',j)
        bvh.pop('EQ13.L',None)
        for h in ['E39','E31']:
            if overlaps(bounds(v['EQ13.L']),boxes[h]):test('twin hand',h,mesh('EQ13.L'),mesh(h),j)
    return dict(code=code,tag=tag,frames=len(range(0,count,step)),mounts=2,from_engine_hz=120,step=step,
                bounds_pass=visited,pairs=pairs,links=list(connections),controls=list(controls),nearest_vertex_mm=near,
                drift_bound_mm={k:m.diff for k,m in gear.items()},idle=m.direction(0),guard=m.direction(288),hits=hits)

if __name__=='__main__':
    folder,trace,output,step=sys.argv[-4:]
    for c in CARD['fittings']:
        for tag in ['lod','detail']:
            data=proof(Path(folder)/c/tag,Path(trace),c,tag,int(step))
            save(Path(output)/(c+'_'+tag+'.json'),data)
            print('PROOF',c,tag,data['frames'],data['hits'],flush=True)
