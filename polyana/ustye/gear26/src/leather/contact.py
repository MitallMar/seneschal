"""Numerical spot checks in a newly reopened Blender source, separate from the GLB re-import."""
from pathlib import Path
from collections import defaultdict
import argparse
import sys
import json

import bpy
from mathutils.bvhtree import BVHTree


def inspect(ob):
    me = ob.data
    me.calc_loop_triangles()
    names = [ob.vertex_groups[v.groups[0].group].name for v in me.vertices]
    points = [v.co for v in me.vertices]
    triangles = [tuple(q.vertices) for q in me.loop_triangles]
    origin = [names[q[0]] for q in triangles]
    tree = BVHTree.FromPolygons(points, triangles, all_triangles=True)

    def cast(x,z,reverse=False):
        y = -.4 if reverse else .4
        point, normal, face, dist=tree.ray_cast((x*.001,y,z*.001), (0,1 if reverse else -1,0),1.)
        if face is not None:
            return origin[face], round(point.y*1000.,3)
        return '-', None

    check = {}
    # Mesh groups name the joined parts, not the metal pins and frames separately.
    # Resolve each shell independently so an unattached pin cannot hide behind its frame.
    parent = list(range(len(points)))
    def find(i):
        while parent[i]!=i:
            i = parent[i]
        return i
    for (a,b,c) in triangles:
        parent[find(b)] = find(a)
        parent[find(c)] = find(a)
    roots = defaultdict(list)
    for q in triangles:
        roots[find(q[0])].append(q)
    bvh = {k:BVHTree.FromPolygons(points, rows, all_triangles=True) for k,rows in roots.items()}
    graph = {k:set() for k in roots}
    for k,geom in bvh.items():
        for n,other in bvh.items():
            if n>k and geom.overlap(other):
                graph[k].add(n)
                graph[n].add(k)
    remaining = set(roots)
    islands = []
    while remaining:
        start = remaining.pop()
        visited = {start}
        todo = [start]
        while todo:
            for other in graph[todo.pop()]:
                if other not in visited:
                    visited.add(other)
                    todo.append(other)
        remaining -= visited
        islands.append([names[n]+'#'+str(len(roots[n])) for n in visited])
    islands.sort(key=len,reverse=True)
    check['shells'] = dict(count=len(roots),failures=len(islands)-1,detached=islands[1:])
    cross = {}
    for k, bv in bvh.items():
        bad = [(i,j) for i,j in bv.overlap(bv)
               if i<j and not set(roots[k][i]).intersection(roots[k][j])]
        if bad:
            p = points[roots[k][bad[0][0]][0]]
            cross[names[k]]=dict(count=len(bad), point=[round(1000*t,1) for t in p])
    check['folds'] = dict(failures=sum(q['count'] for q in cross.values()),by_part=cross)
    def sample(key, xx, zz, allowed, reverse=False):
        misses=[]
        hits=defaultdict(int)
        for x in xx:
            for z in zz:
                part,y=cast(x,z,reverse)
                hits[part]+=1
                if part not in allowed:
                    misses.append([x,z,part])
        check[key]=dict(by_part=dict(hits),failures=len(misses),first=misses[:4],last=misses[-4:])

    if ob.name.startswith('E21'):
        sample('main_tab',range(-17,18,2),range(-118,136,2),['Centre tab','Central brass'])
        sample('flap',range(-108,109,3),range(32,146,3),['Centre tab','Central brass','Chamfered lid','Wool roll',
               'Blanket harness -1','Blanket harness 1'])
        sample('upper',[-84,84],[136],['Shoulder tab -84','Shoulder tab 84'],True)
        sample('lower',[-116,116],[-125],['Shoulder tab -116','Shoulder tab 116'],True)
        check['anchor_surface_y_mm']=[cast(x,z,True) for x,z in [(-84,136),(84,136),(-116,-125),(116,-125)]]
        for k in (-1,1):
            sample('blanket'+str(k),range(k*109-11,k*109+12,2),range(188,260,3),
                   ['Blanket harness '+str(k),'Roll buckle '+str(k)])
    else:
        for k in (-1,1):
            sample('strap'+str(k),range(k*52-6,k*52+7,2),range(-43,41),
                   ['Harness '+str(k),'Buckle '+str(k)])
        sample('flap',range(-77,78),range(6,38,2),
               ['Bound cover','Harness -1','Harness 1','Buckle -1','Buckle 1'])
        sample('loops',[-59,59],range(11,57,3),['Belt keeper -1','Belt keeper 1'],True)
    return check


parser=argparse.ArgumentParser()
parser.add_argument('--out',type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
result = {}
for ob in bpy.context.scene.objects:
    if ob.type=='MESH':
        info = inspect(ob)
        result[ob.name]=info
        print('CONTACT',ob.name,{k:v['failures'] if isinstance(v,dict) else v for k,v in info.items()})
args.out.write_text(json.dumps(result,indent=2),encoding='utf-8')
assert result, 'No meshes'
assert not any(row['failures'] for tests in result.values() for row in tests.values()
               if isinstance(row,dict)), 'One or more contact checks failed. See the JSON evidence.'
