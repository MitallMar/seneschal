"""Audit runtime cage components, self overlaps and closed volume."""
import bpy, bmesh, json, sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import numpy as np
from collections import Counter
out=Path(bpy.data.filepath).parent
def verify(omit=()):
    trees={}; link={}; labels={}; errors={}
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or o.name in omit: continue
        me=o.data
        bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table();bm.faces.ensure_lookup_table()
        coords=[v.co.copy() for v in bm.verts]
        seen=set(); k=0
        for f in bm.faces:
            if f in seen: continue
            q=[f]; fs={f}
            while q:
                for e in q.pop().edges:
                    for alt in e.link_faces:
                        if alt not in fs: fs.add(alt); q.append(alt)
            seen.update(fs)
            k+=1
            mat=Counter(o.data.materials[g.material_index].name for g in fs).most_common()[0][0]
            key=f'{o.name}/{k}/{mat}'
            faces=[[v.index for v in g.verts] for g in fs]
            tree=BVHTree.FromPolygons(coords,faces)
            trees[key]=tree
            link[key]=set()
            labels[key]=[round(1000*t,1) for t in (sum((g.calc_center_median() for g in fs),Vector())/len(fs))]
            n=sum(i<j and not set(faces[i]).intersection(faces[j]) for i,j in tree.overlap(tree))
            tiny=sum(g.calc_area()<1.e-11 for g in fs)
            nonmanifold=sum(not e.is_manifold for g in fs for e in g.edges)
            if n or tiny or nonmanifold: errors[key]=[n,tiny,nonmanifold]
        bm.free()
    for i,k in enumerate(trees):
        for j,l in enumerate(trees):
            if i>=j:continue
            if trees[k].overlap(trees[l]):
                link[k].add(l)
                link[l].add(k)
    visited=set();groups=[]
    for key in link:
        if key in visited:continue
        g={key};queue=[key]
        while queue:
            for n in link[queue.pop()]:
                if n not in g:g.add(n);queue.append(n)
        visited.update(g)
        groups.append(sorted(g))
    groups.sort(key=len,reverse=True)
    view={k:v for k,v in errors.items() if '.R' not in k}
    loose=[[k,labels[k]] for g in groups[1:] for k in g if '.R' not in k]
    print('components',len(link),'connected group sizes',list(map(len,groups)))
    print('self/tiny/nonmanifold',view)
    print('outside main component',loose)
    (out/'contacts.json').write_text(json.dumps(dict(errors=errors,groups=groups,centers_mm=labels,link={k:sorted(v) for k,v in link.items()}),indent=1))
if __name__=='__main__':verify()
