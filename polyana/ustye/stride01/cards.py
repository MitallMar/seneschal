"""One additional version per existing DI. Approval and the current selection are separate decisions."""
from plans import *
from show import HERO
def cards(work,base,release,drafts):
    drafts.mkdir(exist_ok=True)
    for k in KEYS:
        root=release/k
        spec=read(root/'program.json')
        n=len(spec['moves'])
        still=base/'sample1'/(k+'-'+HERO[k][1][0]+'.png')
        shutil.copyfile(still,root/'poster.png')
        source_id=ID[k]
        rows=[]
        def add(f,slot,role,label):
            rows.append(dict(slot=slot,role=role,label=label,path='Stride01/'+k+'/'+f))
        add(k+'.glb','glb','model','Боковой ход · '+TITLES[k])
        add(k+'.blend','master','master','Игровая модель с действиями Blender')
        add('route.json','motion','motion','Путь, контакты, события и стыки')
        add('feet.json','feet','anchors','Восемь опор')
        add('program.json','program','source','Связки и данные показа')
        add('poster.png','poster','image','Кадр из Godot')
        add(k+'.mp4','video','movie','Показ в движении')
        add('proof.json','proof','report','Положение опор и стыки в Godot')
        add('gesture.json','gesture','report','Рабочие части клешней')
        add('blender.json','blender','report','Повторное открытие')
        if k=='K01':
            add('sweep.json','sweep','anchors','Дуга исходного удара')
            add('limit.json','limit','anchors','Край с запасом 23 см')
            add('arc.json','arc','anchors','Отсчёты засады')
        if k=='K02':add('grip.json','grip','anchors','Положение ремня в исходном захвате')
        rec=dict(rev='stride01',state='tested',rights='review',primary='glb',poster='poster',files=rows,
          origin='Stride01 · '+source_id+' · фазы поворота DI-0007@motion01',
          note=f'{n} клипов. Старт в обе стороны, ход, торможение и разворот на 90°. {CAPTIONS[k]}. Масштаб родителя {SCALE[k]:g}, путь отдельно, 30 Гц без оптимизатора. Для просмотра, без замены утверждённых версий.')
        write(drafts/(k+'.json'),dict(id=source_id.split('@')[0],version=rec))
if __name__=='__main__':cards(*map(Path,sys.argv[1:5]))
