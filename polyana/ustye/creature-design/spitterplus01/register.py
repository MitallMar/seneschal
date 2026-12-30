"""One immutable revision of DI-0018. Register and select via the library CLI separately."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pack import *
import cv2 as cv
def build(root,art):
    work=root.parent/'SpitterLook01'
    game=work/'Compact/B'
    full=work/'Looks/B'
    game_info=load(LOOK/'compact.json')['B']
    studio_info=load(LOOK/'checks.json')['B']
    for src,info in [(game,game_info),(full,studio_info)]:
        for ext in ['glb','blend']:assert h(src/('Spitter.'+ext))==info[ext]
    evidence=load(root/'StageTest/fresh-summary.json')
    assert evidence['poses']==1628 and evidence['isolated']
    assert 'CONTROLS OK' in (root/'StageTest/freshui.out').read_text('utf8')
    assert h(root/'IdleWatch.mp4')==load(root/'rest.json')['sha256']
    def rgba(path):return cv.imdecode(np.fromfile(path,'u1'),-1)
    results=[]
    for frame_id in [0,80,110]:
        a=work/'Compact/Game'/('200-C-%03d.png'%frame_id)
        b=root/'Rhythm/Game'/('Spit-O-%03d.png'%frame_id)
        assert camera.compare(frame.read(a),frame.read(b))['same_pixel_map']
        x=rgba(a);y=rgba(b)
        assert np.array_equal(x[:,:,3],y[:,:,3]) and cv.absdiff(x,y).max()<=1
        results.append([frame_id,int(cv.absdiff(x,y).max())])
    proof=dict(revision='spitter02',material='B+ 1K',game=game_info['glb'],studio=studio_info['glb'],
               triangles=28114,clips=8,bones=10,morphs=10,game_engine='Godot 4.8',fps=60,
               stage_zip=h(root/'Stage.zip'),stage_test=evidence,comparison_200px=results,film=load(root/'rest.json'))
    save(root/'Check.json',proof)
    entries=[
       ('glb','model','Б · 1К · сетка для Б+ в комплекте stage',game/'Spitter.glb','Spitter.glb'),
       ('stage','package','Б+ 1К · готовая сцена и стенд Godot 4.8',root/'Stage.zip','Stage.zip'),
       ('guide','source','Подключение Б+ и управление',HERE/'INSTALL.md','README.md'),
       ('master','master','Б · игровая сетка 1К',game/'Spitter.blend','Spitter.blend'),
       ('full','model','Б · для крупного плана 2К',full/'Spitter.glb','SpitterFull.glb'),
       ('fullsource','master','Б · мастер 2К',full/'Spitter.blend','SpitterFull.blend'),
       ('events','anchors','Выстрел и направление пасти',root/'Markers.json','Markers.json'),
       ('art','reference','Рисунок 02 Б',None,'Spitter01/v01/Design.png'),
       ('preview','image','Готовность к выстрелу · Б+ 1К',root/'Ready.png','Ready.png'),
       ('idle','image','Покой · Б+ 1К',root/'Idle.png','Idle.png'),
       ('video','movie','Покой и осмотр · Б+ 1К',root/'IdleWatch.mp4','IdleWatch.mp4'),
       ('proof','report','Проверка двух экземпляров и архива',root/'Check.json','Check.json')]
    assert all(f.is_file() if f else (art/k).is_file()for *_,f,k in entries)
    out=art/'Spitter01/v02'
    out.mkdir(exist_ok=False)
    files=[]
    for slot,role,label,p,name in entries:
        target=out/name if p else art/name
        if p:
            shutil.copyfile(p,target)
            assert h(target)==h(p)
        files.append(dict(slot=slot,role=role,label=label,path=target.relative_to(art).as_posix()))
    version=dict(rev='spitter02',state='tested',rights='review',origin='Valve01 · Bellows01 P17 · SpitterLook01 · локальный FLUX.2 Klein 4B FP8',
       note='Для игровой камеры выбрана отделка Б+ 1К. Брать слот stage, внутри Spitter/SpitterPlus.tscn. Отдельный GLB содержит базу Б без динамического материала мешков. Высота 1,40 м, пять лопастей пасти, восемь действий. Б 2К оставлен для крупных планов. Движения покоя обсуждаются. Свет локации и игровая логика отдельно.',
       primary='glb',poster='preview',files=files)
    save(root/'entry.json',dict(id='DI-0018',version=version))
    print(out,len(files))
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]))