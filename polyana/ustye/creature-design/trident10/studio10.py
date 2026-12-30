"""Blender playback. The post and ground are removable measuring references only."""
from pathlib import Path
import bpy
import sys
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'trident07'))
import studio as core
from studio import book,dest,trace,mode
START={'Takeoff':0,'Hover':84,'Dive':228}

def references(s):
    group=bpy.data.collections.new('Стенд · убрать перед переносом')
    s.collection.children.link(group)
    def placed(label,colour):
        obj=bpy.context.object;obj.name=label
        for parent in list(obj.users_collection):parent.objects.unlink(obj)
        group.objects.link(obj)
        mat=bpy.data.materials.new(name=label)
        mat.diffuse_color=(*colour,1);obj.data.materials.append(mat)
        att=obj.data.color_attributes.new('Display',type='BYTE_COLOR',domain='POINT')
        for q in att.data:q.color=(*colour,1)
        obj.data.color_attributes.active_color=att
    bronze=(.48,.24,.05);wood=(.21,.087,.033);cream=(.88,.75,.51)
    x,y,z=core.loc(book['target'])
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,-1.15,-.035))
    bpy.context.object.scale=(2.6,4.6,.07);placed('Площадка',(.30,.30,.23))
    for label,rad,h,c,mat in [('Мишень',.155,z-.03,(z-.03)/2,wood),
            ('Обод',.181,.029,z-.016,bronze),('Круг',.157,.006,z-.0036,(.75,.105,.02)),
            ('Центр',.04,.002,z-.001,cream)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=56,radius=rad,depth=h,location=(x,y,c))
        placed(label,mat)
    for i,rad in enumerate([.056,.109,.147]):
        bpy.ops.mesh.primitive_torus_add(major_radius=rad,minor_radius=.004,location=(x,y,z-.00425))
        placed('Разметка '+str(i),cream)
    bpy.ops.mesh.primitive_torus_add(major_radius=.48,minor_radius=.008,location=(0,0,-.004))
    placed('Отрыв',bronze)

def build():
    s,r,track,groups=core.assemble(START,'Полёт · взлёт, зависание, пике')
    s.frame_end=356
    s.name=f'Трезубец {core.stem[-2:]} · полёт'
    period=book['beat']
    for f,tag in [(0,'Покой'),(20,'Отрыв'),(61,'Подъём'),(84,'Зависание'),(84+period,f'Период {period} кадров'),
                  (228,'Начало атаки'),(244,'Замах'),(263,'Пике'),(284,'Укол'),(303,'Отход'),(356,'Зависание')]:
        s.timeline_markers.new(tag,frame=f)
    images=[im for im in bpy.data.images if im.packed_file]
    assert len(images)==4
    for im in images:
        if im.colorspace_settings.name!='sRGB':continue
        pic=np.empty(len(im.pixels),np.float32)
        im.pixels.foreach_get(pic)
        for tag in (['Body','Cover.L','Cover.R'] if im.size[0]==2048 else ['Membrane.L','Membrane.R']):
            core.workbench(bpy.data.objects[tag],pic.reshape(im.size[1],im.size[0],4))
    s.view_settings.view_transform='Standard'
    s.sync_mode='FRAME_DROP'
    references(s)
    notes=bpy.data.texts.new('Полёт Пикировщика')
    notes.write('Кадры 0–84 — взлёт. С 84 до 228 — повторяемый цикл зависания. '
                'С 228 до 356 — атака с возвратом в ту же позу. '
                'Кончик жала касается центра мишени на 284. '
                'Ключи записаны на 60 Гц. Движение идёт вместе с Root. '
                'Коллекция стенда служит только для оценки контакта и высоты, в GLB её нет. '
                'Для исходной окраски включите предпросмотр материала. '
                'При циклической прокрутке всей шкалы Blender возвращается с высоты на землю. '
                'Для полёта без сброса повторяйте с 84 по 355, для зависания с 84 по 227.')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=r
    s.frame_set(0);core.pose_view(False)
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                v=a.spaces.active.region_3d
                v.view_distance=5.15
                v.view_location=(0.,-1.17,.95)
                v.view_rotation=Vector((1.,.11,-.38)).to_track_quat('-Z','Y')
    assert bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)=={'FINISHED'}

def check():
    s=bpy.context.scene
    assert Path(bpy.data.filepath).samefile(dest)
    rig,=[ob for ob in s.objects if ob.type=='ARMATURE']
    assert rig['SourceSHA256']==core.sha and len(rig.data.bones)==130 and s.render.fps==60
    assert [st.frame_start for st in rig.animation_data.nla_tracks[0].strips]==list(START.values())
    assert len([im for im in bpy.data.images if im.packed_file])==4
    assert not bpy.utils.blend_paths(absolute=True,packed=False)
    frames=[0,5,11,19.5,20,20.25,22,25.5,33,49,61,72,83.5,84,84.25,85,87,88,89,91,92,104,121,136,157,191,224,227.75,
            228,228.5,239,244,251,260.5,263,266,270,276,280.5,283,283.75,284,284.5,285,287.25,293,302,318,331,351,355.75,356]
    data={name:[] for name in book['parts']}
    for f in frames:
        s.frame_set(int(f),subframe=f-int(f));ctx=bpy.context.evaluated_depsgraph_get()
        for name in data:
            ob=bpy.data.objects[name].evaluated_get(ctx)
            vertices=np.empty((len(ob.data.vertices),3),np.float32)
            ob.data.vertices.foreach_get('co',vertices.ravel())
            m=np.array(ob.matrix_world)
            v=vertices@m[:3,:3].T+m[:3,3]
            if f==284 and name=='Body':
                c=bpy.data.objects['Центр']
                point=np.array(c.location)+[0.,0.,c.dimensions.z*.5]
                err=np.linalg.norm(v-point,axis=1).min()*1000
                print('CONTACT_MM',float(err))
                assert err<.01
            v[:,1]*=-1
            data[name].append(v[:,[0,2,1]].astype('f'))
    trace.mkdir(exist_ok=False)
    np.savez(trace/'samples.npz',frames=np.array(frames),**data)
    print('READ_OK',len(frames),len(rig.data.bones))

if mode=='build':build()
elif mode=='read':check()
else:raise ValueError(mode)
