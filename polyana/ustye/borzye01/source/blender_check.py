"""Read all material studies in empty Blender sessions and verify meshes, weights, bind and actions."""
import bpy,numpy as np,sys,json,hashlib
from pathlib import Path
src,dst=map(Path,sys.argv[-2:])
def digest(seq):
    h=hashlib.sha256()
    for a in seq:h.update(np.ascontiguousarray(a).tobytes())
    return h.hexdigest()
def get(seq,name,dims,dtype='f'):
    a=np.empty(len(seq)*dims,dtype=dtype)
    seq.foreach_get(name,a)
    return a
reports={}
pairs={'M':('Hound01/30-surface/v05/Hound-M-2k-v08.glb','Hound/Hound.glb',25,26792),
'F':('Flanker01/v02/Flanker.glb','Flanker/Flanker.glb',27,30320),
'T':('Matron01/v08/M/Matron.glb','Matron/Matron.glb',33,28786)}
for k,(prev,file,clips,triangles) in pairs.items():
  for step,path in enumerate((src/prev,dst/file)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.fps=60;s.render.fps_base=1.
    assert bpy.ops.import_scene.gltf(filepath=str(path),bone_heuristic='BLENDER')=={'FINISHED'}
    rig,=[o for o in s.objects if o.type=='ARMATURE']
    ob,=[o for o in s.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)]
    assert len(bpy.data.actions)==clips and len(rig.data.bones)==32
    mesh=ob.data
    assert len(mesh.polygons)==triangles
    pos=get(mesh.vertices,'co',3)
    skin=np.array([(v.index,g.group,g.weight) for v in mesh.vertices for g in v.groups],dtype='f')
    arrays=[get(layer.data,'uv',2) for layer in mesh.uv_layers]
    assert len(arrays)>0
    q=dict(mesh=digest([pos,get(mesh.loops,'vertex_index',1,'i')]),uv=digest(arrays),skin=digest([skin]),
        rest=digest([b.matrix_local for b in rig.data.bones]),poses={})
    assert len([im for im in bpy.data.images if list(im.size)==[2048,2048]])>=3
    for act in sorted(bpy.data.actions,key=lambda a:a.name):
        rig.animation_data.action=act
        rig.animation_data.action_slot=act.slots[0]
        probes=[]
        for i in np.linspace(*act.frame_range,5):
            s.frame_set(int(i),subframe=float(i%1))
            deps=bpy.context.evaluated_depsgraph_get()
            probes.append(get(ob.evaluated_get(deps).data.vertices,'co',3))
        q['poses'][act.name]=digest(probes)
    if not step:reports[k]=q
    else:
        print('CHECK',k,len(mesh.polygons),len(q['poses']),[key for key,v in q.items() if v!=reports[k][key]],flush=True)
        assert q==reports[k]
(dst.parent/'review'/'blender.json').write_text(json.dumps(reports,indent=2))
print('PASS',sum(len(q['poses'])*5 for q in reports.values()),'paired poses')
