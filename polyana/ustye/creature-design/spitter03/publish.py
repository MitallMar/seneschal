"""Create a new art directory only. Use the existing DI tools for register and use."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bundle import *
def publish(root,art):
    result=load(root/'technical.json')
    assert result['stage']['ui'] and result['stage']['imported']==2438
    for k,data in master(root).items():assert result[k]==data
    result.update(rev='spitter03',fps=60,role='M6-2',clips=8,triangles=28114,bones=10,morphs=20,
                  pictures=load(root/'visual.json'),video=load(root/'film.json'),archive=h(root/'Stage.zip'))
    assert result['video']['frames']==1380 and h(root/'IdleWatch.mp4')==result['video']['sha256']
    save(root/'Check.json',result)
    inputs=[
      ('glb','model','Б · 1К · для Б+ взять комплект stage','Game/Spitter.glb','Spitter.glb'),
      ('stage','package','Б+ 1К · Актиния и стенд Godot 4.8','Stage.zip','Stage.zip'),
      ('guide','source','Подключение Б+ и управление','README.md','README.md'),
      ('master','master','Б · игровая модель 1К, восемь действий','Game/Spitter.blend','Spitter.blend'),
      ('full','model','Б · для крупного плана 2К','Full/Spitter.glb','SpitterFull.glb'),
      ('fullsource','master','Б · мастер 2К, восемь действий','Full/Spitter.blend','SpitterFull.blend'),
      ('events','anchors','Выстрел и направление пасти','Game/Markers.json','Markers.json'),
      ('art','reference','Рисунок 02 Б',None,'Spitter01/v01/Design.png'),
      ('preview','image','Готовность к выстрелу · Б+ 1К',None,'Spitter01/v02/Ready.png'),
      ('idle','image','Покой «Актиния» · Б+ 1К','Idle.png','Idle.png'),
      ('video','movie','Актиния · покой и осмотр · Б+ 1К','IdleWatch.mp4','IdleWatch.mp4'),
      ('proof','report','Проверка движений и архива','Check.json','Check.json')]
    assert all((root/a if a else art/b).is_file()for *_,a,b in inputs)
    folder=art/'Spitter01/v03'
    folder.mkdir(exist_ok=False)
    files=[]
    for slot,role,label,p,q in inputs:
        target=folder/q if p else art/q
        if p:
            shutil.copyfile(root/p,target)
            assert h(target)==h(root/p)
        files.append(dict(slot=slot,role=role,label=label,path=target.relative_to(art).as_posix()))
    version=dict(rev='spitter03',state='tested',rights='review',origin='Anemone01 · выбор автора · DI-0018@spitter02, Б+ 1К · Valve01, P17, локальный Klein',
        note='Актиния. Выбраны покой Idle на 18 с и осмотр Watch на 5 с. Восемь действий с прежними именами, 10 костей, 20 морфов. Для игровой камеры брать слот stage со сценой Spitter/SpitterPlus.tscn. Отдельный GLB содержит базу Б без динамического материала мешков. Сетка и движения одинаковы у 1К и 2К. Свет локации и игровая логика отдельно.',
        primary='glb',poster='idle',files=files)
    save(root/'entry.json',dict(id='DI-0018',version=version))
    print(folder,len(files),flush=True)
if __name__=='__main__':publish(*map(Path,sys.argv[1:3]))
