"""Publish one immutable study. Data, source and tested art stay versioned separately."""
from pathlib import Path
import sys,json,hashlib,zipfile,shutil
import numpy as np
from PIL import Image
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def write(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def inspect(base):
    report=dict(blender='5.2.1',godot='4.8',fps=60,role='M6-2',revision='spitter01',models={})
    marks={'reference':{'unit':'metre','forward':'-Y','up':'+Z','coordinates':'Blender, root at support centre'},
       'socket':'Muzzle','axis':'local Y','fps':60,'clips':{},'sample_index':'zero-based; Blender frame = tick + 1'}
    for key,source in [('game',('Lite02','GameRig')),('studio',('Pack03','Master'))]:
        folder,prepared=[base/p for p in source]
        content=load(folder/'glb.json')
        info=load(prepared/'source.json')
        assert info['reference_glb']==info['exported_glb']==h(folder/'Spitter.glb')==h(prepared/'Spitter.glb')
        assert info['after']==h(prepared/'Spitter.blend')
        assert len(content['joints'])==10 and len(content['clips'])==8 and content['morphs']==8
        clips=load(folder/'verify/contacts.json')
        assert all(not c['errors'] and c['slip']<1e-6 and c['edge']<0 for c in clips)
        assert all(c['drive_error']<.0002 for c in clips)
        read=load(folder/'lab/accepted.json')
        assert all(i['coverage']==1. for i in read['meshes'].values())
        m=dict(glb=h(prepared/'Spitter.glb'),source=h(prepared/'Spitter.blend'),triangles=content['triangles'],
                joints=content['joints'],meshes=content['meshes'],images=content['images'],
                samples=sum(len(i['poses']) for i in clips),max_drift_m=max(i['slip']for i in clips),
                closest_plate_edge_m=max(i['edge']for i in clips),comparisons=sum(i['points']for i in read['clips'].values()),
                max_vertex_error_m=max(i['peak'] for i in read['clips'].values()),errors=read['clips'])
        report['models'][key]=m
        for clip in clips:
            n=clip['clip']
            positions=np.asarray(clip['poses'])
            if n=='Idle':
                m['height_m']=float(positions[0,2])
                m['width_m']=float(positions[0,3])
            if key=='studio':continue
            record={'ticks':int(positions[-1,0]),'seconds':float(positions[-1,0]/60.),
                    'rest_end':n!='Wilt'}
            if n.startswith('Spit'):
                record['timing']={'prepare':13,'ready':75,'emit_first':90,'emit_end_exclusive':105,'recover':123}
                record['nozzle']=[dict(tick=f,position=positions[f,4:7].tolist(),direction=positions[f,7:10].tolist())for f in range(90,106)]
                record['yaw_at_release_deg']=float(np.degrees(np.arctan2(positions[90,7],-positions[90,8])))
            marks['clips'][n]=record
    assert h(base/'Play/stage/Spitter.glb')==h(base/'Stage02/stage/Spitter.glb')==report['models']['game']['glb']
    for p in ['Play','ZipTest']:
        assert 'CONTROLS OK' in (base/p/'controls.out' if p=='Play' else base/p/'playback.out').read_text()
    report['masks']=load(base/'Final/native.json')
    report['movies']={}
    for name in ('Spitter','Game','Rig'):
        proof=load(base/'Final'/(name+'.json'))
        assert h(base/'Final'/(name+'.mp4'))==proof['sha256']
        report['movies'][name]=proof
    write(base/'Final'/'Markers.json',marks)
    write(base/'Final'/'Check.json',report)
    for k,i in report['models'].items():
        print(k,i['samples'],i['comparisons'],i['max_vertex_error_m'],i['height_m'],i['width_m'])
    print('angles',{n:round(a.get('yaw_at_release_deg',0),2)for n,a in marks['clips'].items() if n.startswith('Spit')})
    return report
def publish(base,art):
    inspect(base)
    output=art/'Spitter01'/'v01'
    listing=[
      ('glb','model','Игровая модель, 1024','GameRig/Spitter.glb','Spitter.glb'),
      ('master','master','Редактируемая игровая сетка','GameRig/Spitter.blend','Spitter.blend'),
      ('full','model','Полная модель, 2048','Master/Spitter.glb','SpitterFull.glb'),
      ('fullsource','master','Полная модель в Blender','Master/Spitter.blend','SpitterFull.blend'),
      ('art','reference','Выбранный рисунок 02 Б','../Design02/M6-2-B.png','Design.png'),
      ('video','movie','Восемь действий в Godot','Final/Spitter.mp4','Spitter.mp4'),
      ('camera','movie','Движение при 150–300 пикселях','Final/Game.mp4','Game.mp4'),
      ('bones','movie','Риг и формы мешков','Final/Rig.mp4','Rig.mp4'),
      ('preview','image','Покой','Final/Rest.png','Rest.png'),
      ('shot','image','Выпуск спор на стенде','Final/Flight.png','Flight.png'),
      ('scale','image','Сравнение двух сеток','Final/Meshes.png','Meshes.png'),
      ('studio','image','Ракурс Blender','Bones/0000.png','Studio.png'),
      ('rig','image','Схема рига на выбросе','Final/Rig.png','Rig.png'),
      ('events','anchors','Направления пасти и метки','Final/Markers.json','Markers.json'),
      ('proof','report','Проверка двух вариантов','Final/Check.json','Check.json'),
      ('stage','package','Стенд Godot 4.8','Final/Stage.zip','Stage.zip')]
    assert all((base/k[3]).is_file()for k in listing)
    output.mkdir(parents=True,exist_ok=False)
    files=[]
    for slot,role,label,source,name in listing:
        p=base/source;q=output/name
        shutil.copyfile(p,q)
        assert h(p)==h(q)
        files.append(dict(slot=slot,role=role,label=label,path=q.relative_to(art).as_posix()))
    version=dict(rev="spitter01",state='study',rights='review',origin='Spitter01 · Blender 5.2.1 и Godot 4.8 · эскиз 02 Б, формы по Bellows01 P17',
         note='Мерка 1,40 м. Десять костей и по четыре формы каждого мешка, восемь движений. Сверены две сетки и перенос всех клипов. Пример спор работает только в отдельном стенде. Урон и игровая интеграция открыты.',
         primary='glb',poster='studio',files=files)
    write(base/'register.json',dict(id='DI-0018',version=version))
if __name__=='__main__':
    base=Path(sys.argv[1])
    if len(sys.argv)>2:publish(base,Path(sys.argv[2]))
    else:inspect(base)
