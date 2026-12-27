"""Generate historical versions only. Application and catalog build are separate operator steps."""
from core import *
import sys

def draft(key):
    k=key=='K01'
    rows=[]
    def add(slot,role,label,path):
        rows.append(dict(slot=slot,role=role,label=label,path='Kosohod01/'+path))
    def m(slot,role,label,path):
        add(slot,role,label,'models/'+key+'/'+path)
    m('glb','model','Под коркой' if k else 'Мокрый камень',key+'G.glb')
    m('master','master','Редактируемая скульптура · карты 4К',key+'-master.blend')
    m('rig','rig','Игровая сетка и авторские клипы',key+'-game.blend')
    m('veins','model','Светлые жилы',key+'B.glb')
    m('earth','model','Охра' if k else 'Серый сланец',key+'E.glb')
    m('feet','anchors','Восемь опор','feet.json')
    m('route','anchors','Внешний путь и масштаб','motion.json')
    if k:
        m('sweep','anchors','Низ лопаты в движении','sweep.json')
        m('limit','anchors','Внешняя граница с запасом 23 см','outline.json')
        m('arc','anchors','Все 229 положений в засаде','arc.json')
        m('chip','map','Маска скрытого скола','chip.png')
    else:m('grip','anchors','Захват ремня','grip.json')
    for size in ('2k','4k'):
        for tag,name in [('albedo','Цвет'),('normal','Нормали'),('orm','Затенение, шероховатость и металл')]:
            m(tag+size,'map',name+' · '+size,size+'/'+tag+'.png')
    m('micro','map','Тонкий рельеф мастера','4k/micro.png')
    add('poster','image','Игровой вид в Godot','Gallery/detail/'+key+'G-three.png')
    add('art','reference','Рисунок K01' if k else 'Рисунок K02','Gallery/'+key+'.png')
    add('video','movie','Сравнение в движении','Косоходы.mp4')
    add('proof','report','Проверка и ограничения','RESULT.md')
    return dict(id='DI-0004' if k else 'DI-0005',version=dict(rev='slate01' if k else 'ford01',
        state='tested',rights='review',origin='Kosohod01 · '+('DI-0004@v01' if k else 'DI-0005@F03_v01_ink')+' · исходная анимация ShiftI26',
        note=('Под коркой. Плита с двумя включениями, зубчатая лопата. Скол виден со взвода спереди и сбоку. Масштаб родителя 1,5.'
        if k else 'Мокрый камень. Холодная плита, крюк и светлый палец. Ремень проверен на плоской полоске. Масштаб родителя 1,38.')+
        ' Художественная проба, выбор автора открыт. Путь отдельно, 30 Гц, без оптимизатора.',primary='glb',poster='poster',files=rows))

if __name__=='__main__':
    dst=Path(sys.argv[1])
    dst.mkdir(parents=True,exist_ok=True)
    for k in ('K01','F03'):write(dst/(k+'.json'),draft(k))
