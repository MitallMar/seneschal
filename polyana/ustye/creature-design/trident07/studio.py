"""Build the playback and manual Blender files. Use the same GLB with no third-party drivers."""
from pathlib import Path
import bpy
import sys,json,hashlib
import numpy as np
from mathutils import Vector

mode,folder,proof=sys.argv[sys.argv.index('--')+1:]
root=Path(folder);trace=Path(proof)
book=json.loads((root/'model.json').read_text('utf8'))
stem=book.get('stem','Trident07')
assert stem in ('Trident07','Trident09','Trident10','Trident11')
model=root/(stem+'.glb')
sha=hashlib.sha256(model.read_bytes()).hexdigest()
dest=root/(stem+'.blend')
hand=root/'Pose.blend'
assert sha==book['sha']
starts={'Unfurl':0,'Guard':240,'Left':420,'Right':660}
groups={'Axis':('01 · Ось и жало','THEME04'),'Bite':('02 · Жвалы','THEME01'),
        'Legs':('03 · Лапы','THEME03'),'Case':('04 · Надкрылья','THEME06'),
        'Wing':('05 · Крылья','THEME09'),'Veins':('06 · Жилки','THEME02'),'Folds':('07 · Складки и края','THEME05')}

def workbench(ob,tex):
    m=ob.data
    old=m.color_attributes.active_color
    for node in ob.active_material.node_tree.nodes:
        if node.type=='VERTEX_COLOR' and not node.layer_name:node.layer_name='Color'
    assert old.name=='Color'
    uv=np.empty(len(m.loops)*2,np.float32)
    m.uv_layers.active.data.foreach_get('uv',uv)
    xy=np.clip(uv.reshape(-1,2),0,1)
    h,w,_=tex.shape
    col=tex[np.minimum((xy[:,1]*h).astype(int),h-1),np.minimum((xy[:,0]*w).astype(int),w-1)].copy()
    oldval=np.empty(len(old.data)*4,np.float32);old.data.foreach_get('color',oldval)
    oldval=oldval.reshape(-1,4)
    if old.domain=='POINT':
        v=np.empty(len(m.loops),np.int32)
        m.loops.foreach_get('vertex_index',v);oldval=oldval[v]
    col*=oldval
    layer=m.color_attributes.new('Display',type='BYTE_COLOR',domain='CORNER')
    layer.data.foreach_set('color',np.ascontiguousarray(col.ravel()))
    m.color_attributes.active_color=layer

def loc(p):return np.array(p)[[0,2,1]]*[.001,-.001,.001]

def pose_view(manual):
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type!='VIEW_3D':continue
            v=a.spaces.active
            v.overlay.show_overlays=manual
            v.overlay.show_floor=False;v.overlay.show_axis_x=False;v.overlay.show_axis_y=False
            v.overlay.show_cursor=False;v.overlay.show_relationship_lines=False
            v.shading.type='SOLID';v.shading.color_type='VERTEX';v.shading.light='STUDIO'
            v.shading.studio_light='paint.sl';v.shading.show_object_outline=False
            v.shading.background_type='VIEWPORT'
            v.shading.background_color=(.17,.155,.132)
            v.region_3d.view_distance=1.36
            v.region_3d.view_perspective='ORTHO'
            v.region_3d.view_location=(0.,.041,.083)
            v.region_3d.view_rotation=Vector((-.38,1.,-.74 if manual else -.37)).to_track_quat('-Z','Y')

def assemble(starts,track_name):
    assert not dest.exists() and not hand.exists()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name='Пикировщик M4 · Трезубец'
    s.unit_settings.system='METRIC';s.unit_settings.length_unit='CENTIMETERS'
    s.render.fps=60;s.render.fps_base=1.
    s.frame_start,s.frame_end=0,900
    assert bpy.ops.import_scene.gltf(filepath=str(model),bone_heuristic='BLENDER',import_pack_images=True)=={'FINISHED'}
    rig,=[ob for ob in s.objects if ob.type=='ARMATURE']
    assert len(rig.data.bones)==book['bones']
    rig.data.display_type='STICK';rig.show_in_front=True;rig['SourceSHA256']=sha
    for b in rig.pose.bones:b.custom_shape=None
    for obj in list(s.objects):
        if obj.name=='Icosphere' and len(obj.data.vertices)==42 and not len(obj.data.materials):
            bpy.data.objects.remove(obj,do_unlink=True)
    assert len([ob for ob in s.objects if ob.type=='MESH'])==len(book['parts'])
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=rig;rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for name,p,tip in zip(book['joints'],book['heads'],book['tips']):
        b=rig.data.edit_bones[name]
        h,z=loc(p),loc(tip)
        assert np.linalg.norm(np.array(b.head)-h)<.00001
        direction=(z-h)/np.linalg.norm(z-h)
        assert np.dot(direction,np.asarray(b.vector)/b.length)>.99999,name
        b.length=float(np.linalg.norm(z-h))
    bpy.ops.object.mode_set(mode='OBJECT')
    buckets={k:rig.data.collections.new(n) for k,(n,col) in groups.items()}
    for name,key in zip(book['joints'],book['groups']):
        b=rig.data.bones[name]
        for c in list(b.collections):c.unassign(b)
        buckets[key].assign(b);b.color.palette=groups[key][1]
    for c in list(rig.data.collections):
        if not len(c.bones):rig.data.collections.remove(c)
    ad=rig.animation_data
    actions={a.name:a for a in bpy.data.actions}
    assert set(actions)==set(starts)
    for t in list(ad.nla_tracks):ad.nla_tracks.remove(t)
    ad.action=None
    track=ad.nla_tracks.new();track.name=track_name
    for tag,f in starts.items():
        strip=track.strips.new(tag,f,actions[tag])
        strip.extrapolation='HOLD_FORWARD';strip.blend_type='REPLACE'
        assert strip.frame_start==f and strip.frame_end==f+book['clips'][tag]
    return s,rig,track,buckets

def build():
    s,rig,track,buckets=assemble(starts,'Трезубец · четыре пробы')
    for f,tag in [(0,'Покой'),(37,'Подъём'),(57,'Вынос'),(82,'Взмах'),(108,'Расправлено'),
                  (152,'Складки'),(181,'В пазу'),(216,'Закрыто'),(240,'Охрана'),(301,'Жвалы'),
                  (323,'Жало'),(396,'Покой'),(420,'Левое крыло'),(636,'Покой'),(660,'Правое крыло'),(876,'Покой')]:
        s.timeline_markers.new(tag,frame=f)
    images=[im for im in bpy.data.images if im.packed_file]
    assert len(images)==4
    for im in images:
        if im.colorspace_settings.name!='sRGB':continue
        pic=np.empty(len(im.pixels),np.float32)
        im.pixels.foreach_get(pic)
        for tag in (['Body','Cover.L','Cover.R'] if im.size[0]==2048 else ['Membrane.L','Membrane.R']):
            workbench(bpy.data.objects[tag],pic.reshape(im.size[1],im.size[0],4))
    s.view_settings.view_transform='Standard'
    notes=bpy.data.texts.new('Как осматривать')
    notes.write('Пикировщик M4. Пробел запускает или останавливает движение. 60 кадров в секунду. '
        'Кадры 0–216 — раскрытие, пробный взмах и укладка. 240–396 — поворот головы, жвалы, крючки и жало. '
        '420–636 — левое крыло, 660–876 — правое. Для просмотра паза скройте Cover.L и CoverInside.L. '
        'Стороны даны для самого зверя. Карты упакованы. Display нужен только для рабочего вида. '
        'Для полного материала включите предпросмотр материала.\n'
        'В файле Pose.blend дорожка NLA выключена, остаётся поза взмаха. Кости доступны для поворота. '
        'Коллекции 06 и 07 показывают жилки и складки. Вращайте Wing.L целиком, затем отдельные жилки. '
        'Локальные оси и родители уже выставлены. Выход за проверенные позы требует контроля пересечений. '
        f'Для возврата к показу откройте {stem}.blend.')
    bpy.context.preferences.filepaths.save_version=0
    s.frame_set(82);pose_view(False)
    rig.select_set(False)
    assert bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)=={'FINISHED'}
    # Keep an independent hand-posing file without fighting evaluated NLA keys.
    rig.select_set(True);bpy.context.view_layer.objects.active=rig
    s.frame_set(82);bpy.context.view_layer.update()
    saved={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    track.mute=True
    for name,m in saved.items():rig.pose.bones[name].matrix_basis=m
    bpy.context.view_layer.update()
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.select_all(action='DESELECT')
    rig.data.bones.active=rig.data.bones['Wing.L']
    rig.pose.bones['Wing.L'].select=True
    buckets['Folds'].is_visible=False
    pose_view(True)
    assert bpy.ops.wm.save_as_mainfile(filepath=str(hand),compress=True)=={'FINISHED'}
    print('BUILD_OK',len(rig.data.bones),flush=True)

def read(manual):
    assert Path(bpy.data.filepath).samefile(hand if manual else dest)
    s=bpy.context.scene
    rig,=[ob for ob in s.objects if ob.type=='ARMATURE']
    assert rig['SourceSHA256']==sha and len(rig.data.bones)==book['bones']
    assert len([im for im in bpy.data.images if im.packed_file])==4
    assert s.render.fps==60 and len(rig.animation_data.nla_tracks[0].strips)==4
    assert rig.animation_data.nla_tracks[0].mute==manual
    assert len(rig.data.collections)==7
    assert not bpy.utils.blend_paths(absolute=True,packed=False)
    frames=[82] if manual else [0,19,28.5,36,49,60,71.5,78,82,91.25,99,108,116,137,149.5,156,169,182,190.5,206,216,231,
        240,260.5,284,301,309.25,323,340,355,369.5,396,406,420,453.5,498,537,580.5,636,660,685.5,752,783.25,821,876,900]
    objects=[o for o in s.objects if o.type=='MESH']
    assert set(o.name for o in objects)==set(book['parts'])
    def points(obj):
        ctx=bpy.context.evaluated_depsgraph_get()
        ob=obj.evaluated_get(ctx)
        vertices=np.empty((len(ob.data.vertices),3),np.float32)
        ob.data.vertices.foreach_get('co',vertices.ravel())
        m=np.array(ob.matrix_world)
        v=vertices@m[:3,:3].T+m[:3,3]
        v[:,1]*=-1
        return v[:,[0,2,1]].astype('f')
    trace.mkdir(exist_ok=False)
    data={o.name:[] for o in objects}
    for f in frames:
        s.frame_set(int(f),subframe=f-int(f))
        for o in objects:data[o.name].append(points(o))
    np.savez(trace/'samples.npz',frames=np.array(frames),**data)
    if manual:
        # Exercise the actual Blender armature in memory. Do not save the test.
        b=rig.pose.bones['Wing.L'];base=b.matrix_basis.copy()
        q=b.rotation_quaternion.copy()
        from mathutils import Quaternion
        b.rotation_mode='QUATERNION'
        b.rotation_quaternion=q@Quaternion((0,0,1),.115)
        bpy.context.view_layer.update()
        delta={tag:float(np.linalg.norm(points(bpy.data.objects[tag])-data[tag][0],axis=1).max()*1000) for tag in data}
        b.matrix_basis=base;bpy.context.view_layer.update()
        error=float(np.linalg.norm(points(bpy.data.objects['Membrane.L'])-data['Membrane.L'][0],axis=1).max()*1000)
        print('MANUAL',delta,'reset',error,flush=True)
        assert delta['Membrane.L']>15 and delta['Membrane.R']<.01 and delta['Body']<.01 and error<.01
        (trace/'hand.json').write_text(json.dumps(dict(delta=delta,reset=error),indent=2))
    print('READ_OK',len(frames),len(objects),len(rig.data.bones),flush=True)

if __name__=='__main__':
    if mode=='build':build()
    elif mode in ('read','hand'):read(mode=='hand')
    else:raise ValueError(mode)
