"""Transplant the imported glTF panels into a copy of the exact approved Blender setup."""
import bpy,sys,hashlib,json
import numpy as np
from pathlib import Path
from mathutils import Vector
mode,model,root,*options=sys.argv[sys.argv.index('--')+1:]
root=Path(root)
model=Path(model)
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
book=json.loads((model/'model.json').read_text('utf8'))
shape=book['stem']=='Trident15'
glb=model/(book['stem']+'.glb')
dest=model/(book['stem']+'.blend')
if options:
    study=Path(options[0])
    meta=json.loads((study/'study.json').read_text('utf8'))
    assert meta['source']==book['sha']
    book['sha']=meta['sha']
    glb=study/'Sting.glb'
    dest=study/'Sting.blend'
assert sha(glb)==book['sha']
scene=bpy.context.scene
rig=bpy.data.objects['Trident']
PANELS=['Body','Cover.L','Cover.R','CoverInside.L','CoverInside.R']

def samples(elements,prop,size,dtype=np.float32):
    arr=np.empty(len(elements)*size,dtype)
    elements.foreach_get(prop,arr)
    return arr.reshape(-1,size)

def display(mesh,mat,tex):
    for node in mat.node_tree.nodes:
        if node.type=='VERTEX_COLOR':node.layer_name='Color'
    layer=mesh.color_attributes['Color']
    uv=samples(mesh.uv_layers.active.data,'uv',2)
    h,w,_=tex.shape
    xy=np.clip(uv,0,1)
    col=tex[np.minimum((xy[:,1]*h).astype(int),h-1),np.minimum((xy[:,0]*w).astype(int),w-1)].copy()
    old=samples(layer.data,'color',4)
    if layer.domain=='POINT':old=old[samples(mesh.loops,'vertex_index',1,np.int32).ravel()]
    col*=old
    tint=mesh.color_attributes.new('Display',type='BYTE_COLOR',domain='CORNER')
    tint.data.foreach_set('color',np.ascontiguousarray(col.ravel()))
    mesh.color_attributes.active_color=tint

def build():
    assert sha(Path(bpy.data.filepath))=='d094d56491046c1d80a3f3f0b52488259fc1059c0bc58782628235e49d34999d'
    if shape:
        assert book['source']=='266e9045c7176ccc5ca8aaad8e03e6185e4fa8fd00d4df9a93b33fa581c0a400'
        assert rig['SourceSHA256']=='e585368a65d9f81987ed7171fc3cc5d52234de8605724a484eba357b602b4b01'
    else:assert rig['SourceSHA256']==book['source']
    assert not dest.exists()
    before=set(bpy.data.objects)
    actions=set(bpy.data.actions)
    assert bpy.ops.import_scene.gltf(filepath=str(glb),bone_heuristic='BLENDER',import_pack_images=True)=={'FINISHED'}
    added=set(bpy.data.objects)-before
    imported={ob.get('label'):ob for ob in added if ob.type=='MESH'}
    print('IMPORTED',list(imported.keys()),flush=True)
    for name in PANELS:
        dst=bpy.data.objects[name]
        obj=imported[name]
        a,b=dst.data,obj.data
        if options and name=='Body':
            # A different weight blend changes inverse-bind roundoff on import.
            ref=samples(a.vertices,'co',3)
            assert np.max(abs(ref-samples(b.vertices,'co',3)))<1.e-7
            b.vertices.foreach_set('co',ref.ravel())
        if shape and name=='Body':
            delta=np.linalg.norm(samples(a.vertices,'co',3)-samples(b.vertices,'co',3),axis=1)
            assert 0<np.count_nonzero(delta)<1100 and delta.max()<.06
        else:assert np.array_equal(samples(a.vertices,'co',3),samples(b.vertices,'co',3))
        assert np.array_equal(samples(a.loops,'vertex_index',1,np.int32),samples(b.loops,'vertex_index',1,np.int32))
        assert list(dst.vertex_groups.keys())==list(obj.vertex_groups.keys())
        assert len(a.polygons)==len(b.polygons)
        dst.data=b
        assert dst.active_material.name.startswith('V2')
        print(name,dst.active_material.name,flush=True)
    if options or shape:
        impulse,=[a for a in set(bpy.data.actions)-actions if a.name.startswith('Dive')]
        nla=rig.animation_data.nla_tracks[0]
        old=nla.strips[-1].action
        nla.strips.remove(nla.strips[-1])
        bpy.data.actions.remove(old,do_unlink=True)
        impulse.name='Dive'
        strip=nla.strips.new('Dive',228,impulse)
        strip.extrapolation='HOLD_FORWARD'
        strip.blend_type='REPLACE'
        actions.add(impulse)
    for ob in added:bpy.data.objects.remove(ob,do_unlink=True)
    for a in set(bpy.data.actions)-actions:bpy.data.actions.remove(a,do_unlink=True)
    for db in [bpy.data.meshes,bpy.data.armatures,bpy.data.materials,bpy.data.images]:
        for item in list(db):
            if not item.users and not item.use_fake_user:db.remove(item)
    print('PACKED',[(im.name,im.users,im.colorspace_settings.name) for im in bpy.data.images],flush=True)
    for tag,names in [('body_paint',PANELS[:1]),('cases_paint',PANELS[1:])]:
        im=bpy.data.images[tag]
        pix=np.empty(len(im.pixels),np.float32)
        im.pixels.foreach_get(pix)
        for name in names:
            ob=bpy.data.objects[name]
            ob.data.name=name
            display(ob.data,ob.active_material,pix.reshape(im.size[1],im.size[0],4))
    rig['SourceSHA256']=book['sha']
    rig['Finish']='В2 · Сколы'
    scene.name='Трезубец 14 · В2 «Сколы»'
    scene.frame_set(84)
    notes=bpy.data.texts['Полёт Пикировщика']
    notes.clear()
    notes.write('В2 «Сколы» · Пикировщик M4. Включите предпросмотр материала для осмотра рельефа и блика. '
                'Кадры 0–84 — взлёт. С 84 до 228 — зависание, 24 взмаха за 2,4 с. '
                'С 228 до 356 — пике с возвратом. На 284 жало в центре мишени. '
                'Для повтора без сброса на землю выберите 84–355, для зависания 84–227. '
                'Ключи при 60 Гц. Перемещение ведёт Root. Коллекцию стенда можно скрыть.')
    bpy.context.view_layer.objects.active=rig
    if shape:
        scene.name='Трезубец 15 · жало вперёд'
        notes.write(' Изгиб от кольца направлен к жвалам. Изменено положение Root в заходе на цель. '
                    'Дополнительного выдвижения нет.')
        scene.frame_set(284)
    if options:
        scene.name='Трезубец 14 · проба жала'
        notes.write(' Проба с выдвижением на 22 мм. В клипе Dive изменены перемещения Sting и Root. '
                    'Крепление иглы изменено только в этой пробе. Пускать с 267 по 300.')
        scene.timeline_markers.new('Жало подобрано',frame=278)
        scene.timeline_markers.new('Жало вернулось',frame=296)
        scene.frame_set(284)
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type!='VIEW_3D':continue
            space=a.spaces.active
            space.overlay.show_overlays=False
            v=space.region_3d
            v.view_distance=1.02
            v.view_perspective='ORTHO'
            v.view_location=(0.,.03,1.76)
            v.view_rotation=Vector((-.449,.748,-.488)).to_track_quat('-Z','Y')
            if options or shape:
                v.view_location=(0.,-2.37,.91)
                v.view_distance=1.14
                v.view_rotation=Vector((1.,.22,-.17)).to_track_quat('-Z','Y')
            if screen==bpy.context.screen:
                space.shading.type='MATERIAL'
                space.shading.use_scene_world=False
                space.shading.use_scene_lights=False
                space.shading.studiolight_background_alpha=0.
                space.shading.studiolight_intensity=1.1
    assert len([im for im in bpy.data.images if im.packed_file])==12
    bpy.context.preferences.filepaths.save_version=0
    assert bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)=={'FINISHED'}

def check():
    assert Path(bpy.data.filepath).samefile(dest)
    assert rig['SourceSHA256']==book['sha'] and len(rig.data.bones)==130
    assert scene.render.fps==60 and scene.frame_end==356 and scene.frame_start==0
    assert [a.name for a in bpy.data.actions]==['Dive','Hover','Takeoff']
    assert [(s.action.name,s.frame_start,s.frame_end) for s in rig.animation_data.nla_tracks[0].strips]==[
        ('Takeoff',0,84),('Hover',84,228),('Dive',228,356)]
    images={im.name:hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file}
    assert len(images)==12 and not bpy.utils.blend_paths(absolute=True,packed=False)
    for name in PANELS:
        ob=bpy.data.objects[name]
        assert ob.data.color_attributes.active_color.name=='Display'
        nodes=ob.active_material.node_tree.nodes
        keys={n.image.name for n in nodes if n.type=='TEX_IMAGE'}
        expected={('body_' if name=='Body' else 'cases_')+d for d in ['paint','orm','tilt','amber','lacquer']}
        if name!='Body':expected.add('cases_transmit')
        assert expected==keys
        assert any(n.type=='BSDF_PRINCIPLED' and n.inputs['Base Color'].is_linked and n.inputs['Normal'].is_linked for n in nodes)
    # Include fractional poses next to the phase boundaries and the strike.
    frames=[0,5,11,19.5,20,20.25,22,25.5,33,49,61,72,83.5,84,84.25,85,87,88,89,91,92,104,121,136,157,191,224,227.75,
            228,228.5,239,244,251,260.5,263,266,270,276,280.5,283,283.75,284,284.5,285,287.25,293,302,318,331,351,355.75,356]
    data={name:[] for name in book['parts']}
    for f in frames:
        scene.frame_set(int(f),subframe=f-int(f))
        ctx=bpy.context.evaluated_depsgraph_get()
        for name in data:
            ob=bpy.data.objects[name].evaluated_get(ctx)
            vertices=samples(ob.data.vertices,'co',3)
            m=np.array(ob.matrix_world)
            v=vertices@m[:3,:3].T+m[:3,3]
            if f==284 and name=='Body':
                c=bpy.data.objects['Центр']
                point=np.array(c.location)+[0.,0.,c.dimensions.z*.5]
                err=float(np.linalg.norm(v-point,axis=1).min()*1000)
                assert err<.01
            v[:,1]*=-1
            data[name].append(v[:,[0,2,1]].astype('f'))
    root.mkdir()
    np.savez(root/'samples.npz',frames=np.array(frames),**data)
    (root/'blender.json').write_text(json.dumps(dict(sha=sha(dest),images=images,contactMM=err,version=bpy.app.version_string),indent=2),'utf8')
    print('REOPENED',len(frames),len(rig.data.bones),err,len(images))

if mode=='build':build()
elif mode=='read':check()
else:raise ValueError(mode)
