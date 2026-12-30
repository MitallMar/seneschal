"""Blender rig, keyed R/L bellows controls and mesh assembly."""
from pathlib import Path
import bpy,sys,numpy as np
from mathutils import Vector,Matrix,Quaternion
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from shape import *
from motion import *
def armature():
    arm=bpy.data.armatures.new('M6-2 | skeleton')
    rig=bpy.data.objects.new('Spitter',arm)
    bpy.context.collection.objects.link(rig)
    rig.select_set(True);bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    for name,(parent,a,b) in joints().items():
        eb=arm.edit_bones.new(name);eb.head=a;eb.tail=b
        if parent:eb.parent=arm.edit_bones[parent]
        eb.align_roll((1,0,0))
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.display_type='OCTAHEDRAL';rig.show_in_front=True
    for pb in rig.pose.bones:
        pb.rotation_mode='QUATERNION'
        if pb.name.startswith('Socket.'):
            for k in MORPHS:
                pb[k]=0.
                pb.id_properties_ui(k).update(min=0.,max=1.,default=0.)
            pb.bone.color.palette='THEME03'
        elif pb.name=='Muzzle':pb.bone.color.palette='THEME04'
    return rig
def set_pose(rig,p,frame=None):
    b=rig.pose.bones['Valve']
    b.scale=(p['valve'],1.,p['valve'])
    if frame is not None:b.keyframe_insert(data_path='scale',frame=frame,group='Valve')
    for name,rotation in rotations(p).items():
        bone=rig.pose.bones[name]
        ref=bone.bone.matrix_local.to_quaternion()
        bone.rotation_quaternion=(ref.inverted()@rotation@ref).normalized()
        if frame is not None:bone.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=name)
    for x in ('L','R'):
        sock=rig.pose.bones['Socket.'+x]
        for k,w in zip(MORPHS,p[x]):
            sock[k]=float(w)
            if frame is not None:sock.keyframe_insert(data_path='["'+k+'"]',frame=frame,group=sock.name)
    if frame is None:rig.update_tag()
def actions(rig,clips):
    rig.animation_data_create()
    out={}
    for name,length in clips.items():
        a=bpy.data.actions.new(name)
        rig.animation_data.action=a
        for f in range(length+1):
            set_pose(rig,pose(name,f),f+1)
        for group in a.layers[0].strips[0].channelbags:
            for fc in group.fcurves:
                for k in fc.keyframe_points:k.interpolation='LINEAR'
        a.use_fake_user=True
        a.use_frame_range=True;a.frame_start=1;a.frame_end=length+1
        for f,label in ([(13,'Inflate'),(75,'Aimed'),(90,'Release'),(105,'End'),(123,'Recovery')] if name.startswith('Spit') else []):
            mk=a.pose_markers.new(label);mk.frame=f+1
        out[name]=a
    return out
def activate(rig,name):
    a=bpy.data.actions[name]
    rig.animation_data.action=a
    rig.animation_data.action_slot=a.slots[0]
    bpy.context.scene.frame_start=1
    bpy.context.scene.frame_end=int(a.frame_end)
    bpy.context.scene.frame_set(1)
def attach(rig,part,material=None):
    mesh=bpy.data.meshes.new(part.name)
    mesh.from_pydata(part.v.tolist(),[],part.f)
    mesh.update()
    assert not mesh.validate(verbose=True),part.name
    ob=bpy.data.objects.new(part.name,mesh)
    bpy.context.collection.objects.link(ob)
    ob.parent=rig
    mesh.polygons.foreach_set('use_smooth',np.ones(len(part.f),dtype=bool))
    uv_layer=mesh.uv_layers.new(name='Surface')
    uv_layer.uv.foreach_set('vector',np.array(part.uvs,dtype='f').ravel())
    if material:mesh.materials.append(material)
    vg={}
    for i,inf in enumerate(part.w):
        assert abs(sum(inf.values())-1)<.00001
        for k,v in inf.items():
            if k not in vg:vg[k]=ob.vertex_groups.new(name=k)
            vg[k].add([i],v,'REPLACE')
    if part.shapes:
        ob.shape_key_add(name='Basis')
        for k,coords in part.shapes.items():
            sk=ob.shape_key_add(name=k,from_mix=False)
            sk.data.foreach_set('co',np.asarray(coords,dtype='f').ravel())
            curve=sk.driver_add('value')
            d=curve.driver;d.type='AVERAGE'
            var=d.variables.new();var.type='SINGLE_PROP'
            var.targets[0].id=rig
            var.targets[0].data_path='pose.bones["Socket.'+part.name[-1]+'"]["'+k+'"]'
    am=ob.modifiers.new('M6 · armature','ARMATURE')
    am.object=rig;am.use_deform_preserve_volume=False
    return ob
def plain_material(name,col):
    ma=bpy.data.materials.new(name)
    ma.use_nodes=True
    bs=ma.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=col
    ma.diffuse_color=col
    bs.inputs['Roughness'].default_value=.56
    return ma
def prepare():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    bpy.context.preferences.filepaths.save_version=0
    s.render.fps=RATE;s.unit_settings.system='METRIC'
    s.render.use_compositing=False
    s.name='M6-2 | Плевун'
    return s
def assemble(root,draft=True,lite=False):
    s=prepare();rig=armature()
    parts=anatomy(root.parent/'Bellows01'/'P17'/'solution.npz',draft,lite)
    obs={}
    for p in parts:
        name=p.name
        c=(.45,.045,.04,1.) if name.startswith('Bellows') else ((.7,.50,.30,1.) if name.startswith('Hood') else (.36,.21,.128,1.))
        obs[name]=attach(rig,p,plain_material(name,c))
    bpy.context.view_layer.update()
    rig['Lite']=bool(lite)
    return s,rig,parts,obs
def muzzle(rig):
    b=rig.pose.bones['Muzzle']
    return np.array(b.head),np.array((b.tail-b.head).normalized())
def evaluated(ob,g):
    me=ob.evaluated_get(g).data
    return sac.verts(me).astype(float)
