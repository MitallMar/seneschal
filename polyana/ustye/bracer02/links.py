"""Part attachment graph and pairwise geometry test on labelled Sculta pieces.
Report both the intended mounts and unexpected contacts physically, before merging.
"""
from pathlib import Path
import sys,json,time,itertools,numpy as np
from mathutils.bvhtree import BVHTree as Tree
sys.path.insert(0,str(Path(__file__).parent))
from arm import parts,save,read
def expected(k,all_parts):
    name=k.split('_')[1]
    if k=='Hide_body':return []
    if k.startswith('Horn'):return ['Hide_body']
    if name.startswith('leaf'):
        return ['Horn'+name[4]+'_'+name[:5]]+(['Iron_'+name+'foot'] if 'Iron_'+name+'foot' in all_parts else [])
    if name.startswith('facing') or name.startswith('side') or name.startswith('fold') or name.startswith('belt'):
        return ['Hide_body']
    if name.startswith('seam'):return ['Wrap_facing'+name[4]]
    if name.startswith('piping'):return ['Wrap_side'+name[-1]]
    if name.startswith('lock'):return ['Wrap_belt'+name[4]]
    if name.startswith('ring') or name.startswith('tail'):return ['Wrap_belt'+name[-1]]
    if name.startswith('axis'):return ['Bronze_ring'+name[-1],'Wrap_belt'+name[-1]]
    if name.startswith('bar'):return ['Bronze_ring'+name[-1]]
    if name.startswith('keeper'):return ['Hide_tail'+name[-1]]
    if name.startswith('hole'):return ['Hide_tail'+name[4]]
    return []
def contacts(d,suffix):
    geo={name:(v,f,Tree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)) for name,v,f in parts(d/('raw'+suffix+'.glb'))}
    graph={name:[] for name in geo}
    counts={};nearest={}
    for k,l in itertools.combinations(geo,2):
        a,b,c=geo[k];x,y,z=geo[l]
        if np.any(a.max(0)<x.min(0)-.36) or np.any(x.max(0)<a.min(0)-.36):continue
        hits=c.overlap(z)
        if hits:
            graph[k].append(l);graph[l].append(k)
            counts[k+'/'+l]=len(hits)
    missing=[]
    for k in graph:
        for l in expected(k,graph):
            if l not in graph[k]:
                v,t,bvh=geo[k];p,f,tree=geo[l]
                gap=min(min(tree.find_nearest(t)[3] for t in v),min(bvh.find_nearest(t)[3] for t in p))
                missing.append((k,l,round(gap,3)))
    top={k:[i for i in v if not i.startswith(('Iron_leaf','Bronze_leaf'))] for k,v in graph.items() if k.startswith('Horn')}
    print('BR_LINK',d.name,suffix,len(geo),'missing',len(missing),missing[:6],'plates',top)
    return dict(graph=graph,contacts=counts,missing=missing)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    save(Path(args[0]),{Path(d).name+s:contacts(Path(d),s) for d in args[1:] for s in ('','_lod')})
