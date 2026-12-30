"""One Blender study, both actions in NLA and sampled after a fresh load."""
from pathlib import Path
import bpy
import sys
import hashlib
import json
from mathutils import Vector
import numpy as np

mode,folder,proof=sys.argv[sys.argv.index('--')+1:]
root=Path(folder)
trace=Path(proof)
model=root/'Trident04.glb'
sha=hashlib.sha256(model.read_bytes()).hexdigest()
dest=root/'Trident04.blend'


def workbench(ob,tex):
    # Display-only attribute with the existing base colour map sampled at vertices.
    # Preserve the underlying UV material and vertex colours in the shader.
    m=ob.data
    if not m.uv_layers:return
    old=m.color_attributes.active_color
    assert old is not None
    for node in ob.active_material.node_tree.nodes:
        if node.type=='VERTEX_COLOR' and not node.layer_name:node.layer_name=old.name
    uv=np.empty(len(m.loops)*2,np.float32)
    m.uv_layers.active.data.foreach_get('uv',uv)
    xy=np.clip(uv.reshape(-1,2),0,1)
    h,w,_=tex.shape
    col=tex[np.minimum((xy[:,1]*h).astype(int),h-1),np.minimum((xy[:,0]*w).astype(int),w-1)].copy()
    oldval=np.empty(len(old.data)*4,np.float32)
    old.data.foreach_get('color',oldval)
    oldval=oldval.reshape(-1,4)
    if old.domain=='POINT':
        v=np.empty(len(m.loops),np.int32)
        m.loops.foreach_get('vertex_index',v)
        oldval=oldval[v]
    col*=oldval
    layer=m.color_attributes.new('Display',type='BYTE_COLOR',domain='CORNER')
    layer.data.foreach_set('color',np.ascontiguousarray(col.ravel()))
    m.color_attributes.active_color=layer


def build():
    assert not dest.exists()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name='Трезубец · левое крыло'
    s.unit_settings.system='METRIC'
    s.unit_settings.length_unit='CENTIMETERS'
    s.render.fps=60
    s.frame_start,s.frame_end=0,150
    assert bpy.ops.import_scene.gltf(filepath=str(model),bone_heuristic='TEMPERANCE',import_pack_images=True)=={'FINISHED'}
    rig,=[ob for ob in s.objects if ob.type=='ARMATURE']
    rig.data.display_type='STICK'
    rig.show_in_front=True
    rig['source']=sha
    ad=rig.animation_data
    actions={a.name:a for a in bpy.data.actions}
    assert set(actions)=={'Stow','Deploy'}
    for t in list(ad.nla_tracks):
        ad.nla_tracks.remove(t)
    ad.action=None
    track=ad.nla_tracks.new()
    track.name='Крыло · закрытие и раскрытие'
    for tag,f in [('Stow',0),('Deploy',90)]:
        strip=track.strips.new(tag,f,actions[tag])
        strip.extrapolation='HOLD_FORWARD'
    for f,tag in [(0,'Опора'),(22,'Средний'),(31,'Длинный'),(47,'К спине'),(58,'В пазу'),(72,'Покой'),
                   (90,'Открытие'),(106,'Вынос'),(117,'Длинный'),(123,'Средний'),(138,'Размах')]:
        s.timeline_markers.new(tag,frame=f)
    mat=bpy.data.objects['Deck'].active_material
    images=[n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE']
    assert len(set(images))==3
    for im in images:
        if not im.packed_file:im.pack()
    pic=next(im for im in images if im.colorspace_settings.name=='sRGB')
    pixels=np.empty(len(pic.pixels),np.float32)
    pic.pixels.foreach_get(pixels)
    for name in ['Deck','Lid']:
        workbench(bpy.data.objects[name],pixels.reshape(pic.size[1],pic.size[0],4))
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=bpy.data.objects['Long']
    s.frame_set(0)
    s.view_settings.view_transform='Standard'
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type!='VIEW_3D':continue
            v=a.spaces.active
            v.overlay.show_overlays=False
            v.shading.type='SOLID';v.shading.color_type='VERTEX';v.shading.light='STUDIO'
            v.shading.studio_light='paint.sl';v.shading.show_object_outline=False
            v.region_3d.view_distance=1.30
            v.region_3d.view_perspective='ORTHO'
            v.region_3d.view_location=(.12,.113,.038)
            v.region_3d.view_rotation=Vector((-.5,.87,-1.)).to_track_quat('-Z','Y')
    notes=bpy.data.texts.new('О пробе')
    notes.write('Пробел запускает движение. 0–72 складывание, 90–138 раскрытие. Частота 60 Гц. '
                'Только левое крыло и створка. Для осмотра пазов скрыть Lid и LidLining. '
                'Действия Stow и Deploy в NLA. Для просмотра костей включить наложения. '
                'На сгибе поперечные сечения поворачиваются по цепочке. '
                'Для исходной окраски включить предпросмотр материала. Атрибут Display — подсказка для рабочего вида.')
    bpy.context.preferences.filepaths.save_version=0
    assert bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)=={'FINISHED'}


def sample():
    assert Path(bpy.data.filepath).samefile(dest)
    s=bpy.context.scene
    rig,=[ob for ob in s.objects if ob.type=='ARMATURE']
    assert len(rig.data.bones)==29 and rig['source']==sha
    assert len([im for im in bpy.data.images if im.packed_file])==3
    assert s.render.fps==60 and len(rig.animation_data.nla_tracks[0].strips)==2
    frames=[0,12,22,25.5,31,34.25,39,47,51,58,65.5,72,81,90,96.5,99,106,112,117,123,128.25,132,138,150]
    trace.mkdir(exist_ok=False)
    objects=[o for o in s.objects if o.type=='MESH']
    assert len(objects)==16
    data={o.name:[] for o in objects}
    for f in frames:
        s.frame_set(int(f),subframe=f-int(f))
        ctx=bpy.context.evaluated_depsgraph_get()
        for o in objects:
            ob=o.evaluated_get(ctx)
            vertices=np.empty((len(ob.data.vertices),3),np.float32)
            ob.data.vertices.foreach_get('co',vertices.ravel())
            m=np.array(ob.matrix_world)
            v=vertices@m[:3,:3].T+m[:3,3]
            v[:,1]*=-1
            data[o.name].append(v[:,[0,2,1]].astype('f'))
    np.savez(trace/'samples.npz',frames=np.array(frames),**data)
    print('READ_OK',len(frames),len(objects),len(rig.data.bones),flush=True)


if mode=='build':build()
elif mode=='read':sample()
else:raise ValueError(mode)
