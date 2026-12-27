"""Generate three version entries beside the registry drafts. No automatic changes to the workshop book."""
from pathlib import Path
import sys
from bridge import ART, FAMILY, BASE, KIT, Catalog, require, read, save
from equipment.records import BOOK, draft

def entries(catalog):
    result={}
    root=ART/'Shield01'
    evidence=read(root/'checks/series.json')
    for code,form in FAMILY.items():
        ref,version=catalog.resolve(code)
        d=draft(catalog,code,ref)['entry']
        key,rev=ref.split('@')
        require(rev=='v01' and version['origin'].startswith('Щиты Устья · Shield01'),'check identity')
        r=read(catalog.file(ref,'recipe'))
        proof=evidence['items'][code]
        setup=BOOK['profiles']['pass']['fit']
        kit={k:v for k,v in setup['kit'].items() if k!='EQ18'}
        kit.update(E21='DI-0053@E21_model01',EQ14='DI-0108@watch01',EQ34='DI-0085@EQ34_model01')
        d.update(profile='pass',unit='mm',axes=r['axes'],report='shield01/README.md',
                 construction=dict(recipe=ref+'/recipe',builder=ref+'/code',program='forge.py',
                    materials=form['labels'],intent=form['note'],parameters=form['base'],limits=form['limits'],
                    count=proof['parts'],keep=['центр и сечение хвата','наклон креплений','контур и толщина жёстких деталей'],
                    allow=['жёсткая установка в левую руку','пересборка в пределах рецепта с повторной проверкой']),
                 fit=dict(actor=KIT,rigs=list(BOOK['rig01'].values()),hand='L',mount='ShieldHook',rotation_glb_deg=-r['cant'],
                          local_rotation_axis_glb='+Z',origin_mm=[0,0,0],reference=BASE,kit=kit,hidden=['EQ18','EQ18_yoke','E11']),
                 outer_surface='Обе сетки. Габариты и зазор до основы в слотах geometry и mount.',
                 motion=dict(sample_hz=120,rest=False,clips=['Watch','Grasp'],evidence=ref+'/poses',samples=proof['tested']),
                 joint_limits='У щита нет подвижных суставов. Использованы позы пальцев Outfit01.',
                 neighbors=list(kit.values()),contacts=dict(pairs=proof['compared'],crossings=0,
                     control_shift_mm=24,minimum_control_pairs=proof['control_min'],
                     scope='Сетка щита против 24 видимых групп на шести фигурах. Прикосновение под нагрузкой не проверялось.'),
                 decision='Автор выбрал серию щитов и компактные ячейки. Конкретный облик предложен для просмотра.',
                 open=['художественная оценка','блок и замах','переноска','положение между отсчётами','свойства игры','права на выпуск'])
        result[key]=dict(code=code,versions={rev:d})
    return result

if __name__=='__main__':
    cat=Catalog()
    if len(sys.argv)>2:
        cat.cards=cat.registry.read_catalog(Path(sys.argv[2]))
    save(Path(sys.argv[1]),entries(cat))
