"""Only replace the Dive action of the source NLA. Preserve all original meshes and textures."""
import bpy,sys,hashlib,json
from pathlib import Path
from mathutils import Vector
from math import floor
import numpy as np
mode,model,root=sys.argv[sys.argv.index('--')+1:]
root=Path(root);model=Path(model)
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
book=json.loads((model/'model.json').read_text('utf8'))
glb=model/'Trident16.glb';dest=model/'Trident16.blend'
assert sha(glb)==book['sha']
scene=bpy.context.scene
rig=bpy.data.objects['Trident']

def build():
    assert sha(Path(bpy.data.filepath))=='7f5b5226649edd640225ffc7330f1f0c8d4ea08732583f5ee9b70537114be4d7'
    assert rig['SourceSHA256']==book['source'] and not dest.exists()
    before={group:set(getattr(bpy.data,group)) for group in
            ['objects','actions','meshes','armatures','materials','images','node_groups','collections']}
    before_meshes={name:bpy.data.objects[name].data for name in book['parts']}
    assert bpy.ops.import_scene.gltf(filepath=str(glb),bone_heuristic='BLENDER',import_pack_images=True)=={'FINISHED'}
    added={group:set(getattr(bpy.data,group))-old for group,old in before.items()}
    new,=[a for a in added['actions'] if a.name.startswith('Dive')]
    assert tuple(new.frame_range)==(0.,128.)
    nla=rig.animation_data.nla_tracks[0]
    old=nla.strips[-1].action
    assert old.name=='Dive'
    nla.strips.remove(nla.strips[-1])
    bpy.data.actions.remove(old,do_unlink=True)
    new.name='Dive'
    strip=nla.strips.new('Dive',228,new)
    strip.extrapolation='HOLD_FORWARD';strip.blend_type='REPLACE'
    added['actions'].remove(new)
    for group,objects in added.items():
        for ob in objects:getattr(bpy.data,group).remove(ob,do_unlink=True)
    assert all(bpy.data.objects[name].data==obj for name,obj in before_meshes.items())
    assert len(bpy.data.actions)==3 and len([im for im in bpy.data.images if im.packed_file])==12
    rig['SourceSHA256']=book['sha']
    scene.name='Трезубец 16 · толчок брюшком'
    scene.frame_set(277)
    scene.timeline_markers.new('Подготовка брюшка',frame=277)
    scene.timeline_markers.new('Толчок',frame=281)
    scene.timeline_markers.new('Отдёргивание',frame=289)
    notes=bpy.data.texts['Полёт Пикировщика']
    notes.clear()
    notes.write('Трезубец 16 · В2. Взлёт 0–84, зависание 84–228, пике 228–356. '
                'На кадре 277 брюшко отведено, на 284 кончик жала касается мишени, на 289 виден возврат. '
                'Для повтора укола выберите 262–304. В Dive изменены только повороты Abdomen, Belly и Sheath. '
                'Жало не выдвигается. Частота 60 кадров в секунду.')
    bpy.context.view_layer.objects.active=rig
    point=rig.matrix_world @ rig.pose.bones['Thorax'].head
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type!='VIEW_3D':continue
            space=a.spaces.active;space.overlay.show_overlays=False
            v=space.region_3d
            v.view_perspective='ORTHO'
            v.view_location=point+Vector((0.,-.035,.013))
            v.view_distance=1.38
            v.view_rotation=Vector((1.,.09,-.10)).to_track_quat('-Z','Y')
    bpy.context.preferences.filepaths.save_version=0
    assert bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)=={'FINISHED'}

def check():
    assert Path(bpy.data.filepath).samefile(dest)
    assert rig['SourceSHA256']==book['sha'] and len(rig.data.bones)==130
    assert scene.render.fps==60 and scene.frame_end==356 and scene.frame_start==0
    assert scene.frame_current==277
    assert [(s.action.name,s.frame_start,s.frame_end) for s in rig.animation_data.nla_tracks[0].strips]==[
        ('Takeoff',0,84),('Hover',84,228),('Dive',228,356)]
    images={im.name:hashlib.sha256(im.packed_file.data).hexdigest() for im in bpy.data.images if im.packed_file}
    assert len(images)==12 and not bpy.utils.blend_paths(absolute=True,packed=False)
    frames=[0,20,20.25,62,83.5,84,86,138,227.75,228,229,248,259.75,260,261,263,266,267,269,271,273,274,275,
            276,276.75,277,277.25,278,279,280,281,282,283,283.75,284,284.25,285,286,287,288,289,290,291,
            293,295,298,301,304,305,329,355.75,356]
    data={name:[] for name in book['parts']}
    for f in frames:
        scene.frame_set(floor(f),subframe=f-floor(f))
        ctx=bpy.context.evaluated_depsgraph_get()
        for name in data:
            ob=bpy.data.objects[name].evaluated_get(ctx)
            vertices=np.empty((len(ob.data.vertices),3),'f')
            ob.data.vertices.foreach_get('co',vertices.ravel())
            m=np.array(ob.matrix_world)
            v=vertices@m[:3,:3].T+m[:3,3]
            if f==284 and name=='Body':
                c=bpy.data.objects['Центр']
                point=np.array(c.location)+[0.,0.,c.dimensions.z*.5]
                err=float(np.linalg.norm(v[book['rawTip']]-point)*1000)
                assert err<.001
            v[:,1]*=-1
            data[name].append(v[:,[0,2,1]].astype('f'))
    root.mkdir()
    np.savez(root/'samples.npz',frames=np.array(frames),**data)
    (root/'blender.json').write_text(json.dumps(dict(sha=sha(dest),images=images,contactMM=err,version=bpy.app.version_string),indent=2),'utf8')
    print('REOPENED',len(frames),len(rig.data.bones),err,len(images))
dict(build=build,read=check)[mode]()
