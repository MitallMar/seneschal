"""Full-body, per-clip contact test, arm-relative and posed surface in Blender mm.
Can compare raw part sets and finished GLBs and repeat half a frame later.
"""
from pathlib import Path
import numpy as np,sys,json,time,collections
from mathutils.bvhtree import BVHTree as Tree
sys.path.insert(0,str(Path(__file__).parent))
from arm import Body,TAGS,joined,save,params,read
def tree(v,f):return Tree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
def inspect(src,items,dest,rate=1,step=1,finished=False,clips=()):
    t=time.perf_counter();b=Body(src)
    results={}
    gear=[]
    for d in items:
        for lod in ('','_lod'):
            name=d.name+lod
            path=d/'coat'/('steel'+lod+'.glb') if finished else d/('raw'+lod+'.glb')
            v,f,tags=joined(path)
            gear.append((name,v,f,tags,tree(v,f)))
            results[name]=dict(cases=0,byclip={},fail=[],control=[])
    mn=np.min([g[1].min(0) for g in gear],0)-.1
    mx=np.max([g[1].max(0) for g in gear],0)+.1
    for clip,frame,m in b.poses(rate,only=clips,skip=step):
        world=b.skin(m)
        for tag in TAGS:
            p=b.local(tag,world,m)
            # Exact triangle AABB rejection. Include even triangles whose three
            # corners lie outside the box on different sides.
            cand=np.ones(len(b.f),dtype=bool)
            for j in (2,1,0):
                k=np.flatnonzero(cand);a=p[b.f[k],j]
                cand[k]=(a.min(1)<=mx[j])&(a.max(1)>=mn[j])
            selected=b.f[cand]
            ix,fi=np.unique(selected.ravel(),return_inverse=True)
            fi=fi.reshape(-1,3)
            assert len(fi)>30
            body=tree(p[ix],fi)
            negative=tree(p[ix]+[0,-13.,0],fi) if clip=='Bend' and frame==0 else None
            for key,points,faces,names,group in gear:
                hits=body.overlap(group)
                entry=results[key];entry['cases']+=1
                entry['byclip'][clip]=entry['byclip'].get(clip,0)+1
                if negative:entry['control'].append(len(negative.overlap(group)))
                if hits:
                    fs=np.array(hits)
                    hit=points[faces[fs[:,1]]].reshape(-1,3)
                    a,r,z=params(hit);a+=(a<0)*360 if np.ptp(a)>180 else 0
                    contacts=collections.Counter(map(str,names[fs[:,1]]))
                    entry['fail'].append(dict(clip=clip,frame=frame,tag=tag,n=len(hits),
                        parts=dict(contacts),arc=np.round([a.min(),a.max()],1).tolist(),
                        axial=np.round([z.min(),z.max()],1).tolist(),
                        body=b.v[selected[fs[0,0]]].mean(0).round().astype(int).tolist()))
    for k,item in results.items():
        failures=item['fail']
        print('BR_SCREEN',k,item['cases'],'hits',len(failures),dict(collections.Counter(v['clip'] for v in failures)),
              'max',max(failures,key=lambda v:v['n'],default='-'),'control',item['control'],flush=True)
        if item['control']:assert len(item['control'])==2 and min(item['control'])>0
    seconds=round(time.perf_counter()-t,3)
    print('BR_SECONDS',seconds,flush=True)
    save(dest,dict(source=b.g.sha,rate=rate,skip=step,seconds=seconds,results=results))
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    inspect(Path(args[0]),[Path(k) for k in args[5:]],Path(args[1]),int(args[2]),int(args[3]),args[4]=='final')
