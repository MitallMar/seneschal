"""Blender BVH tests on rigid shells, driven by measured Godot poses."""
import sys,itertools
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from core import *

def tree(v,faces):
    return BVHTree.FromPolygons(v.tolist(),faces,all_triangles=True)

def pairs(v,f,owner):
    index=np.flatnonzero(owner==owner[0])
    assert len(index) and np.all(owner[f]==owner[f[:,:1]])
    links={}
    for i in np.unique(owner):
        ids=np.flatnonzero(owner==i)
        dst=np.full(len(owner),-1)
        dst[ids]=np.arange(len(ids))
        polys=np.flatnonzero(owner[f[:,0]]==i)
        links[i]=(ids,polys,dst[f[polys]].tolist())
    return links

def shape(m,meta):
    v,f=m['v'],m['f']
    pieces=[]
    bad=[]
    for rec in meta['parts']:
        k=rec['point']
        h=rec['start']
        faces=f[h:h+rec['faces']]-k
        p=v[k:k+rec['count']]
        assert faces.min()==0 and faces.max()==len(p)-1
        e=np.vstack((faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]))
        assert len(np.unique(e,axis=0))==len(e)
        assert np.all(np.unique(np.sort(e,axis=1),axis=0,return_counts=True)[1]==2)
        q=tree(p,faces.tolist())
        hits=[(i,j) for i,j in q.overlap(q) if i<j and not set(faces[i]).intersection(faces[j])]
        if hits:bad.append([rec['name'],len(hits),hits[:2]])
        pieces.append((rec['name'],q,p.min(0),p.max(0)))
    touch={k:set() for k,*_ in pieces}
    for (name,t,lo,hi),(name2,u,lo2,hi2) in itertools.combinations(pieces,2):
        if (hi<lo2).any() or (hi2<lo).any():continue
        if t.overlap(u):
            touch[name].add(name2)
            touch[name2].add(name)
    seen=set()
    islands=[]
    for name in touch:
        if name in seen:continue
        todo={name}
        island=set()
        while todo:
            label=todo.pop()
            island.add(label)
            todo.update(touch[label]-island)
        seen.update(island)
        islands.append(sorted(island))
    return dict(self_hits=bad,groups=islands,touch={k:sorted(v) for k,v in touch.items()})

def run(base,key,probe,tag,stride=1):
    names,pts,bones,clips=arrays(probe,tag)
    meta=read(base/'parts.json')
    with np.load(base/'cage.npz') as data:m=dict(data)
    assert meta['names']==names
    report=shape(m,meta)
    print(key,'self',report['self_hits'][:12],'islands',[x if len(x)<8 else len(x) for x in report['groups']],flush=True)
    links=pairs(m['v'],m['f'],m['owner'])
    bypart=np.array([p['name'] for p in meta['parts']])[m['part']]
    parent=meta['parent']
    defects={}
    parted={}
    grazes={}
    frames=0
    for label,clip in clips.items():
        for k in sorted(set(range(0,len(clip['P']),stride))|{len(clip['P'])-1}):
            frames+=1
            cache={}
            lo,hi=np.zeros((34,3)),np.zeros((34,3))
            for i,(ids,polys,faces) in links.items():
                p=pose(clip,k,m['v'][ids],i)
                lo[i]=p.min(0)
                hi[i]=p.max(0)
                cache[i]=tree(p,faces)
            possible=(hi[:,None]>=lo[None,:]).all(2)
            cand=set(zip(*np.where(np.triu(possible&possible.T,1))))
            for i,j in itertools.combinations(links,2):
                direct=i==parent[j] or j==parent[i]
                if not direct and (i,j) not in cand:continue
                hit=cache[i].overlap(cache[j])
                if direct and not hit:
                    parted.setdefault((names[i],names[j]),{}).setdefault(label,[]).append(k)
                if not hit:continue
                if direct and not (names[j].startswith('finger') or names[i].startswith('finger')):continue
                groups=np.unique([int(m['part'][links[i][1][a]])*1000+int(m['part'][links[j][1][b]]) for a,b in hit],return_counts=True)
                for q,count in zip(*groups):
                    p1,p2=(meta['parts'][a]['name'] for a in divmod(q,1000))
                    dst=grazes if direct else defects
                    dst.setdefault((p1,p2),{}).setdefault(label,[]).append([k,int(count)])
        print(label,'done',flush=True)
    for symbol,dst in [('cross',defects),('detached',parted),('jaws',grazes)]:
        report[symbol]={' / '.join(pair):d for pair,d in dst.items()}
        def brief(d):
            if symbol=='detached':return sum(len(q) for q in d.values())
            vals=[pair for items in d.values() for pair in items]
            return len(vals),max(x[1] for x in vals)
        print(symbol,len(dst),[(k,brief(d)) for k,d in dst.items()][:20],flush=True)
    report.update(frames=frames,tag=tag,stride=stride)
    write(base/('contacts-'+tag+'.json'),report)

if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:]
    run(Path(a[0]),a[1],Path(a[2]),a[3],int(a[4]))
