"""Draft a non-current version of E18. Use library.py for the actual admission."""
from pathlib import Path
import sys,json
def draft(home):
    files=[]
    def add(k,role,what,path):
        assert (home/path).is_file()
        files.append(dict(slot=k,role=role,label=what,path='Bracer02/'+path))
    for k,label in [('seat','Выемка'),('crest','Широкая боковина')]:
        prefix='' if k=='seat' else 'wide_'
        for key,role,name,path in [
                ('rigid' if k=='seat' else 'glb','model','Подробно','coat/steel.glb'),
                ('rigid_lod' if k=='seat' else 'lod','model','Походная сетка','coat/steel_lod.glb'),
                ('match','model','Палитра пилота','coat/special.glb'),
                ('match_lod','model','Палитра пилота в походе','coat/special_lod.glb'),
                ('master','master','Послойная сцена Blender','coat/edit.blend'),
                ('sculta','source','Исходник Sculta','raw.sculta'),('sculta_lod','source','Походная сборка Sculta','raw_lod.sculta'),
                ('recipe','source','Параметры, щитки, крепления','recipe.json')]:
            add(prefix+key,role,label+' · '+name,k+'/'+path)
        add(prefix+'icon','reference',label+' · иконка','inventory/'+k+'/icon.png')
    for key,name,path in [('glb','Подтяжка ремней · 8 ключей','steel.glb'),('lod','Подтяжка ремней в походе','steel_lod.glb'),
                          ('control','Палитра пилота с ключами','special.glb'),('control_lod','Палитра пилота с ключами в походе','special_lod.glb')]:
        add(key,'model',name,'seat/drive/'+path)
    add('weights','source','Две руки, шесть клипов · 60 Гц','seat/straps.json')
    add('plain','source','Контроль ремней без решётки','seat/plain.json')
    add('pattern','source','Поверхность и линии кроя','source/pattern.json')
    add('code','package','Программы и данные для повторной сборки','source/bracer02.zip')
    add('proof','report','Как сравнить и что осталось открытым','REVIEW.md')
    add('checks','source','Проверки, размеры и хеши','source/evidence.json')
    add('view','image','На руке орка · до и после','pair.png')
    add('stage','image','Просмотр в Godot','live.png')
    add('camera','source','Положения и матрицы камер','frames/cameras.json')
    add('film','movie','На сгибе и у уступа','comparison.mp4')
    for k,label in [('arm','На орке'),('wrist','У запястья'),('elbow','Край у локтя'),('back','Застёжки'),
                    ('arm_clay','Форма без окраски'),('front','Отдельно'),('field16','Поле 16 м'),('field32','Поле 32 м')]:
        add(k,'image',label,'frames/seat_'+k+'.png')
    return dict(id='DI-0107',version=dict(rev='fit02',origin='Bracer02 · E18 · DI-0045@rig01 · DI-0107@pilot01 · щитки DI-0001@v09',
        state='study',rights='review',note='Для мужчины-орка. Крой с выемкой, второй вариант с широкой боковиной. В glb и lod восемь ключей ремней. Для движения использовать weights и опоры Sleeve.R/L из DI-0045@rig01/bind. На открытой руке. Одежда, оружие и новые клипы не проверены.',
        primary='glb',poster='icon',files=files))
if __name__=='__main__':
    a=draft(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(len(a['version']['files']),'slots')
