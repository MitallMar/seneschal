"""Promote two approved actions by name on copies of the packed Drift scene."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'spitter01'))
from out import export
import model
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text('utf8'))
def save(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n','utf8')
dest,key,mode=sys.argv[-3:]
root=Path(dest)
folder=root/key
rig=bpy.data.objects['Spitter']
scene=bpy.context.scene
look=HERE.parent/'spitterlook01'
maps=load(look/('checks.json' if key=='Full' else 'compact.json'))['B']['maps']
def sign(a):
    rows=[(fc.data_path,fc.array_index,[(k.interpolation,*k.co,*k.handle_left,*k.handle_right)for k in fc.keyframe_points])
           for l in a.layers for st in l.strips for ch in st.channelbags for fc in ch.fcurves]
    return hashlib.sha256(repr((rows,a.frame_end,[(m.name,m.frame)for m in a.pose_markers])).encode()).hexdigest()
def check():
    assert {a.name:sign(a)for a in bpy.data.actions}==load(folder/'curves.json')
    assert set(a.name for a in bpy.data.actions)==set(model.LENGTHS)
    assert scene.render.fps==60 and len(rig.data.bones)==10
    assert {im.name:hashlib.sha256(im.packed_file.data).hexdigest()for im in bpy.data.images if im.name in maps}==maps
if mode=='pack':
    assert hashfile(Path(bpy.data.filepath))==load(HERE.parent/'anemone01/checks.json')['files']['Anemone.blend']
    folder.mkdir(exist_ok=False)
    signed={}
    for name in model.LENGTHS:
        src={'Idle':'Anemone','Watch':'Attend'}.get(name,name)
        signed[name]=sign(bpy.data.actions[src])
        if name!=src:
            bpy.data.actions.remove(bpy.data.actions[name],do_unlink=True)
            bpy.data.actions[src].name=name
    save(folder/'curves.json',signed)
    if key=='Full':
        for name,digest in maps.items():
            src=root.parent/'SpitterLook01/Looks/B'/(name[3:]+'.png')
            assert hashfile(src)==digest
            original=bpy.data.images[name]
            image=bpy.data.images.load(str(src),check_existing=False)
            image.colorspace_settings.name=original.colorspace_settings.name
            image.pack()
            image.filepath='//'+name+'.png'
            original.user_remap(image)
            bpy.data.images.remove(original)
            image.name=name
    model.activate(rig,'Idle')
    note=bpy.data.texts['Актиния']
    note.clear()
    note.write('Плевун · DI-0018@spitter03. Idle — покой 18 с (кадры 1–1081), Watch — осмотр 5 с.\nЧастота 60 Гц. На кости Valve общий ключ Petals и пять локальных Lip1–Lip5.\nДля игрового материала Б+ взять сцену SpitterPlus.tscn из Stage.zip. В Blender видна основа Б.')
    check()
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Spitter.blend'),compress=True)
else:
    check()
    assert rig.animation_data.action.name=='Idle' and scene.frame_end==1081
    marks=load(root.parent/'Anemone01/Input/Spitter01/v02/Markers.json')
    marks['revision']='spitter03'
    marks['clips']['Idle'].update(ticks=1080,seconds=18.)
    for name,spec in marks['clips'].items():
        model.activate(rig,name)
        assert spec['ticks']==scene.frame_end-1 and spec['seconds']==spec['ticks']/60.
        for event in spec.get('nozzle',[]):
            scene.frame_set(event['tick']+1)
            p,d=model.muzzle(rig)
            assert np.max(np.abs(np.array(event['position']+event['direction'])-np.r_[p,d]))<1e-6
    save(folder/'Markers.json',marks)
    model.activate(rig,'Idle')
    info=export(folder,rig,True)
    assert len(info['clips'])==8 and info['morphs']==20 and info['triangles']==28114
print("SPITTER03 OK",key,mode)
