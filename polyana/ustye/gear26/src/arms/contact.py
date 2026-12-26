"""Contact check, on the separate named components saved in arms.blend.
Run after loading arms.blend in a fresh Blender.
"""
import bpy
import sys
import json
from pathlib import Path
from mathutils.bvhtree import BVHTree


def audit(group):
    items=[]
    fold=[]
    for o in group.objects:
        if o.type!='MESH':
            continue
        me=o.data
        me.calc_loop_triangles()
        verts=[o.matrix_world @ v.co for v in me.vertices]
        faces=[tuple(f.vertices) for f in me.loop_triangles]
        tree=BVHTree.FromPolygons(verts,faces,all_triangles=True)
        items.append((o.name,tree))
        bad=[(a,b) for a,b in tree.overlap(tree) if a<b and set(faces[a]).isdisjoint(faces[b])]
        if bad:
            fold.append((o.name,len(bad),bad[:3]))
    contacts={name:set() for name,tree in items}
    for i,(name,tree) in enumerate(items):
        for other,tree2 in items[:i]:
            if tree.overlap(tree2):
                contacts[name].add(other)
                contacts[other].add(name)
    todo=set(contacts)
    islands=[]
    while todo:
        root=todo.pop()
        component,stack={root},[root]
        while stack:
            new=todo.intersection(contacts[stack.pop()])
            component.update(new)
            todo.difference_update(new)
            stack.extend(new)
        islands.append(sorted(component))
    islands.sort(key=lambda c:-len(c))
    print('CONTACT',group.name,len(items),'parts',len(islands),'assemblies',islands[1:],'self',fold,flush=True)
    return dict(pieces=len(items), assemblies=islands, self_cross=fold,
                touching={k:sorted(v) for k,v in contacts.items()})


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if '--challenge' in args:
        # Perturb one isolated part in memory. Do not write to the source file.
        group=bpy.data.collections['E11']
        metal=next(o for o in group.objects if o.name.endswith(' · umbo'))
        metal.location.y-=1.
        bpy.context.view_layer.update()
        assert len(audit(group)['assemblies'])==2, 'detached boss passed'
        metal.location.y+=1.
        bpy.context.view_layer.update()
        args.remove('--challenge')
        print('CHALLENGE disconnected boss rejected')
    result={name:audit(bpy.data.collections[name]) for name in ('E02','E11','E02_lod','E11_lod')}
    if args:
        Path(args[0]).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    assert all(len(d['assemblies'])==1 and not d['self_cross'] for d in result.values())
