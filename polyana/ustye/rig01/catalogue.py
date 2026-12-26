"""Make review drafts only. Never change current P2 or assign a new DI here."""
import sys,json,hashlib
from pathlib import Path
src=Path(__file__).parent
bodies=json.loads((src/'landmarks.json').read_text('utf8'))
def entry(slot,role,label,path):
    return dict(slot=slot,role=role,label=label,path='Rig01/'+path)
def save(d,k,o):
    (d/(k+'.json')).write_text(json.dumps(o,ensure_ascii=False,indent=2),encoding='utf8')
def draft(folder):
    folder.mkdir(exist_ok=True,parents=True)
    things=[]
    def general(v):
        return [entry('proof','report','Проба посадки и границы','REVIEW.md'),entry('code','package','Исходники и измеренные профили','source/pilot.zip')]
    for name,p in bodies.items():
        di='DI-%04d'%p['id']
        files=[entry('glb','model','Шесть клипов · 61 кость',name+'/body.glb'),entry('master','master','Риг и движения Blender',name+'/master.blend'),
               entry('bind','source','Суставы и опоры',name+'/bind.json'),entry('mapping','source','Перенос Mesh2Motion',name+'/mapping.json'),
               entry('view','image','На фигуре','frames/'+name+'_Bend_1.png'),entry('arm','image','Наруч','frames/'+name+'_Bend_0.png'),
               entry('climb','image','Уступ','frames/'+name+'_Climb_1.png')]+general(name)
        v=dict(rev='rig01',origin=di+'@p2/master · Tripo03 · Rig01 · Mesh2Motion CC0 для трёх движений',state='study',rights='review',
               note='Пилот примерки, руки и метровый уступ. Пропорции учебные. Открыты пальцы, плечевые швы и полная проверка движения.',primary='glb',poster='view',files=files)
        save(folder,name,dict(id=di,version=v))
        for key,f,role,label in [('glb','coat/steel.glb','model','Подробно'),('lod','coat/steel_lod.glb','model','Походная'),
                             ('dark','coat/special.glb','model','Тёмная отделка'),('dark_lod','coat/special_lod.glb','model','Тёмная в походе'),
                             ('recipe','recipe.json','source','Профиль и сборка'),('sculta','raw.sculta','source','Sculta'),
                             ('sculta_lod','raw_lod.sculta','source','Sculta, походная'),('master','coat/edit.blend','master','Послойный Blender')]:
            things.append(entry(key if name=='human_m' else name+'_'+key,role,label+' · '+di,name+'/'+f))
    things+=general('item')+[entry('icon','reference','Иконка с подробной модели','human_m/coat/steel.png'),
        entry('trophy','model','Щитки L09, исходная форма','scutes.glb'),entry('origin','image','Над лопаткой','frames/hound.png'),
        entry('cut','image','Снятый панцирь','frames/scutes.png'),entry('fit','image','Посадка на руке','frames/human_m_Bend_0.png'),
        entry('audit','source','Результаты по деталям','source/finalparts.json')]
    v=dict(rev='pilot01',origin='Rig01 · DI-0001@v09 · Sculta 0.5.1 · Blender 5.2.1',state='study',rights='review',
       note='Один рецепт для шести фигур на открытой руке. Основная выдача для human_m. Примерка на куртку, оружие и щит остаётся открытой.',primary='glb',poster='icon',files=things)
    save(folder,'hound',dict(id='auto',title='Наручи «Гончая»',kind='gear',family='Наручи Устья',aliases=['E18-hound'],
        tags=['E18','L09','наручи','панцирь','ярус I','примерка','Sculta'],links=[dict(to='DI-0001',note='Щитки над лопаткой v09')]+[dict(to='DI-%04d'%p['id'],note='Мерка rig01') for p in bodies.values()],version=v))
if __name__=='__main__':draft(Path(sys.argv[1]))
