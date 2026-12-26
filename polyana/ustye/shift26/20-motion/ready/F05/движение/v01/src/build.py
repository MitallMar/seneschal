"""Usage: blender --background --factory-startup --threads 2 --python-exit-code 1 --python build.py -- F01 OUT"""
import bpy,json,sys,time,struct
from pathlib import Path
from mathutils import Vector as V,Matrix as M
sys.path.insert(0,str(Path(__file__).parent))
from surface import Surface

def rig_for(animal):
    data=bpy.data.armatures.new(animal.id+'_Skeleton')
    rig=bpy.data.objects.new(animal.id+'_Rig',data)
    bpy.context.collection.objects.link(rig)
    rig.show_in_front=True
    data.display_type='STICK'
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    for k,(a,b,par) in animal.bones.items():
        bone=data.edit_bones.new(k)
        bone.head=a;bone.tail=b
        if par:bone.parent=data.edit_bones[par]
        bone.use_connect=False
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig
def animate(rig,animal):
    scene=bpy.context.scene
    rig.animation_data_create()
    mats={b.name:b.matrix_local.copy() for b in rig.data.bones}
    first=None
    for clip,count in animal.clips.items():
        act=bpy.data.actions.new(clip);act.use_fake_user=True
        rig.animation_data.action=act
        if first is None:first=act
        prev={}
        for i in range(count+1):
            poses,_=animal.pose(clip,i/count)
            for k,(_,_,parent) in animal.bones.items():
                bone=rig.pose.bones[k]
                basis=mats[k].inverted() @ (poses[parent].inverted() if parent else M.Identity(4)) @ poses[k] @ mats[k]
                rot=basis.to_quaternion().normalized()
                if k in prev:rot.make_compatible(prev[k])
                prev[k]=rot.copy()
                bone.rotation_mode='QUATERNION'
                bone.rotation_quaternion=rot;bone.location=basis.translation
                bone.keyframe_insert('rotation_quaternion',frame=1+i,group=k)
                bone.keyframe_insert('location',frame=1+i,group=k)
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for p in curve.keyframe_points:p.interpolation='LINEAR'
        rig.animation_data.action=None
    rig.animation_data.action=first
    scene.frame_start=1;scene.frame_end=animal.clips[first.name]+1
    scene.frame_set(1)
def save(animal,out):
    t0=time.perf_counter()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.fps=30
    scene.unit_settings.system='METRIC'
    scene.render.threads_mode='FIXED';scene.render.threads=2
    rig=rig_for(animal)
    surf=Surface(animal.id)
    if animal.id in ['F01','F03']:
        from carapace import sculpt
    elif animal.id=='F05':
        from beaver import adult as sculpt, extras
    elif animal.id=='F04':
        from owl import sculpt
    else:
        from vole import sculpt
    sculpt(surf,animal)
    ob=surf.build(rig,out)
    if animal.id=='F05':extras(surf,rig,out)
    animate(rig,animal)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type='SOLID';sp.shading.color_type='VERTEX'
            sp.overlay.show_overlays=False
            sp.region_3d.view_distance=2.55 if animal.id!='F02' else 1.65
            sp.region_3d.view_location=(0,-.12,.2)
            sp.region_3d.view_rotation=V((1,2,-1)).to_track_quat('-Z','Y')
    rig.select_set(True);ob.select_set(True);bpy.context.view_layer.objects.active=rig
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(animal.id+'.blend')),compress=True)
    glb=out/(animal.id+'.glb')
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',export_yup=True,export_skins=True,
                             export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False,
                             export_force_sampling=True,export_frame_step=1,export_vertex_color='ACTIVE',
                             export_anim_slide_to_zero=True,export_optimize_animation_size=True,
                             export_morph=False,export_rest_position_armature=True,export_extras=False)
    buf=glb.read_bytes()
    doc=json.loads(buf[20:20+struct.unpack_from('<I',buf,12)[0]])
    prims=[p for m in doc['meshes'] for p in m['primitives']]
    triangles=sum(doc['accessors'][p['indices']]['count']//3 for p in prims)
    clips={a['name']:max(doc['accessors'][s['input']]['max'][0] for s in a['samplers']) for a in doc['animations']}
    meta=dict(id=animal.id,verts=len(surf.pts),quads=sum(len(f)==4 for f in surf.polys),triangles=triangles,
              positions=sum(doc['accessors'][p['attributes']['POSITION']]['count'] for p in prims),
              patches=len(surf.patches),attributes=list(prims[0]['attributes']),joints=len(doc['skins'][0]['joints']),clips=clips,
              seconds=time.perf_counter()-t0)
    if animal.id=='F05':meta['per_mesh']={m['name']:sum(doc['accessors'][p['indices']]['count']//3 for p in m['primitives']) for m in doc['meshes']}
    print(json.dumps(meta))
    (out/'build.json').write_text(json.dumps(meta,indent=2))
    assert set(animal.clips)==set(clips),clips
    assert all(abs(n/30-clips[c])<.0001 for c,n in animal.clips.items())
    assert all({'WEIGHTS_0','JOINTS_0','TEXCOORD_0','COLOR_0'}<=set(p['attributes']) for p in prims)
if __name__=='__main__':
    id,directory=sys.argv[sys.argv.index('--')+1:]
    out=Path(directory).resolve()
    assert not (out/'READY.md').exists()
    out.mkdir(parents=True,exist_ok=True)
    if id in ['F01','F03']:
        from crab import Crab
        animal=Crab(id)
    elif id=='F05':
        from beaver import Beaver
        animal=Beaver(id)
    elif id=='F04':
        from owl import Owl
        animal=Owl(id)
    elif id=='F02':
        from vole import Vole
        animal=Vole(id)
    save(animal,out)
