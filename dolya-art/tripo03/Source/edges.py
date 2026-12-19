"""Read-only topology and joint-area notes for the original quad exports. No geometry changes are saved."""
from pathlib import Path
import bpy, bmesh, json, sys, collections
root=Path(sys.argv[sys.argv.index('--')+1])
for file in sorted((root/"Models").glob("*_p2.fbx")):
    dist=root/'Reports'/(file.stem+'_edges.json')
    if dist.exists(): continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert 'FINISHED' in bpy.ops.import_scene.fbx(filepath=str(file),use_anim=False,use_image_search=False)
    bpy.context.view_layer.update()
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    report=[]
    for o in objs:
        bm=bmesh.new();bm.from_mesh(o.data)
        bm.transform(o.matrix_world)
        z0,z1=min(v.co.z for v in bm.verts),max(v.co.z for v in bm.verts)
        h=z1-z0
        arc=max(o.dimensions[0],o.dimensions[1])
        midx=(max(v.co.x for v in bm.verts)+min(v.co.x for v in bm.verts))*.5
        midy=(max(v.co.y for v in bm.verts)+min(v.co.y for v in bm.verts))*.5
        def region(v):
            x=max(abs(v.x-midx),abs(v.y-midy))/h
            z=(v.z-z0)/h
            if z>=.835: return "head_neck"
            if z<=.11: return "feet"
            if x>.18 and .38<=z<=.61: return "hands"
            if x>.127 and z>.53: return "arms"
            if z<.43: return "legs"
            if z<.615: return "waist"
            return "torso"
        def inspect(b):
            counts=collections.Counter()
            mult=collections.Counter()
            for e in b.edges:
                n=len(e.link_faces)
                if n==2:continue
                center=(e.verts[0].co+e.verts[1].co)*.5
                (mult if n>2 else counts)[region(center)]+=1
            return dict(boundary=dict(counts),crowded=dict(mult),loose=sum(len(x.link_edges)==0 for x in b.verts))
        raw=inspect(bm)
        rest=set(bm.verts)
        patches=[]
        while rest:
            stack=[rest.pop()];count=0
            while stack:
                v=stack.pop()
                count+=1
                for e in v.link_edges:
                    nxt=e.other_vert(v)
                    if nxt in rest:
                        stack.append(nxt);rest.remove(nxt)
            patches.append(count)
        bm2=bm.copy()
        bmesh.ops.remove_doubles(bm2,verts=list(bm2.verts),dist=h*.00001)
        welded=inspect(bm2)
        report.append(dict(object=o.name,unmodified=raw,components=sorted(patches,reverse=True),weld_simulation=welded))
        print("ORIGINAL",file.stem,len(patches),sorted(patches,reverse=True)[:4],raw,"NEAR",welded)
        bm2.free();bm.free()
    dist.write_text(json.dumps(report,indent=2),encoding="utf-8")
