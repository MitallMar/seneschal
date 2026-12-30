"""Audit exported skinned surfaces in mm. Contact permissions are per part."""
from pathlib import Path
import numpy as np
import sys,json,time
import igl
from igl.copyleft.cgal import remesh_self_intersections
sys.path.insert(0,str(Path(__file__).resolve().parent))
import wing as w
from shell import mf,check,BASE
from build import GLB,dump,sha
from mesh import geometry
sys.path.insert(0,str(BASE/'workshop/kinematics/volumes'))
from surface import Tree

SEAMS=set()
def joint(*names):
    for i,a in enumerate(names):
        for b in names[i+1:]:SEAMS.add(tuple(sorted((a,b))))
joint('Deck','Seat1','Seat2','CapPin','CapKnuckle')
joint('Lid','Seat1','Seat2','CapPin','CapKnuckle')
joint('Deck','Socket')
joint('Socket','Rotor','Arm')
joint('Arm','Wrist','Fork')
for blade in ['Long','Mid','Short']:
    joint('Wrist','Fork','Arm',blade)
# Each blade root meets the wrist; no blade meets any other blade.


def get_parts(folder):
    file=folder/'Trident04.glb'
    book=json.loads((folder/'model.json').read_text('utf8'))
    assert sha(file)==book['sha']
    g=GLB(file)
    xyz,j,weights,f=g.geometry()
    assert np.all(weights[:,0]==1.) and g.names==w.NAMES
    off=base=0
    pieces={}
    for name,(n,l) in book['parts'].items():
        key=name.replace('Lining','')
        pieces.setdefault(key,[]).append((slice(off,off+n),f[base:base+l]))
        base+=l;off+=n
    data={}
    for key,sub in pieces.items():
        a,b=sub[0][0].start,sub[-1][0].stop
        q=np.column_stack([xyz[a:b]*1000,j[a:b,0]])
        p,ids=np.unique(q,axis=0,return_inverse=True)
        tri=ids[np.concatenate([faces for sl,faces in sub])-a]
        data[key]=(p[:,:3].copy(),tri,p[:,3].astype(int))
    return g,book,data


def world(g,clip,t):
    v=g.forward(clip,t)@g.bind
    v[:,:,:3,3]*=1000
    return v


def points(data,m):
    x,f,ids=data
    return w.k.act(m[ids,:3,:3],x)+m[ids,:3,3]


def topology(x,f):
    edges=f[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    _,c=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    normals=np.cross(x[f[:,1]]-x[f[:,0]],x[f[:,2]]-x[f[:,0]])
    h=remesh_self_intersections(x,f,detect_only=True,cutoff=500)[2]
    return [int(np.sum(c!=2)),int(np.sum(np.linalg.norm(normals,axis=1)<1.e-12)),len(h)]


def assess(g,parts,root,tags,folder):
    # Refit a single BVH to the whole assembly. Exclude only the declared joints.
    verts,faces,labels,base=[],[],[],0
    names=list(parts)
    for i,(tag,(x,f,j)) in enumerate(parts.items()):
        verts.append(x);faces.append(f+base);labels.extend([i]*len(f));base+=len(x)
    names=np.array(names);labels=np.array(labels)
    tree=Tree(root,np.vstack(verts),np.vstack(faces))
    def probe(P):
        hits=tree.hits(np.vstack(list(P.values())))
        assert len(hits)<len(tree.rows)
        pairs=np.sort(labels[hits[:,:2].astype(int)],axis=1)
        return {'/'.join(sorted((names[i],names[j]))):int(n) for (i,j),n in
                zip(*np.unique(pairs,axis=0,return_counts=True))}
    bad=w.forward(w.pose([.66],early=True))[0]@w.BIND
    fault=probe({key:points(val,bad) for key,val in parts.items()})
    assert any(('Lid' in n and any(b in n for b in ['Long','Mid','Short'])) for n in fault),fault
    print('early cover',fault,flush=True)
    result={'fault':fault,'clips':{}}
    for clip,t in tags:
        start=time.monotonic()
        failures={};joints={};closed={};gap={};inj={};self_hits=0
        allm=world(g,clip,t)
        ref={}
        for i,m in enumerate(allm):
            P={k:points(v,m) for k,v in parts.items()}
            hits=probe(P)
            for pair,num in hits.items():
                target=joints if tuple(pair.split('/')) in SEAMS else failures
                target.setdefault(pair,[]).append((i,num))
            if i in (0,len(t)-1):ref[str(i)]=np.concatenate(list(P.values()))
        def abridge(d):return {k:[len(v),v[0],max(v,key=lambda row:row[1])] for k,v in d.items()}
        result['clips'][clip]=dict(n=len(t),hits=abridge(failures),seams=abridge(joints))
        print(clip,len(t),round(time.monotonic()-start,1),'hits',abridge(failures),flush=True)
        if clip=='Stow':
            stow=list(ref.values())
        elif clip=='Deploy':
            result['loopError']=float(max(abs(a-b).max() for a,b in zip(stow,reversed(list(ref.values())))))
    tree.close()
    return result


def run(folder,root,step):
    g,book,parts=get_parts(folder)
    top={k:topology(x,f) for k,(x,f,j) in parts.items()}
    print('topology',[(k,v) for k,v in top.items() if any(v)],flush=True)
    tags=[(k,np.linspace(0,n/w.RATE,n*step+1 if step else 13)) for k,n in w.LENGTHS.items()]
    report=assess(g,parts,root,tags,folder)
    report.update(topology=top,sha=book['sha'])
    dump(folder/('audit'+str(step)+'.json'),report)


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]))
