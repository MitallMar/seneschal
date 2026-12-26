"""Only admit checked Axe01 assets. No guessing new numbers, no silent replacement."""
from pathlib import Path
import json,sys,hashlib,subprocess
from PIL import Image
here=Path(__file__).resolve().parent
lib=here.parent/'library/library.py'
art=Path('C:/Polyana/Dolya/art/Axe01')
qa=Path('C:/Polyana/_work/Ustye/Axe01')
order=('ples','stem','rasklin')
notes=dict(ples="Короткая борода, ясень и железная проушина. Для работы у воды.",
           stem="Волокнистый серп, открытая дуга и изогнутое топорище.",
           rasklin="Гранёные пластины под двойной скобой. Ступенчатый обух.")
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,obj):
    data=json.dumps(obj,ensure_ascii=False,indent=2)+'\n'
    if p.exists():
        if read(p)!=obj:raise ValueError('Change needs a fresh version '+str(p))
        return
    p.write_text(data,encoding='utf-8')
def assemble(k):
    root=art/'items'/k
    rec=read(root/'recipe.json')
    used=read(qa/'assembly.json')
    for mode in ('raw','raw_lod'):
        for ext,field in [('glb','glb'),('sculta','source')]:
            assert sha(root/(mode+'.'+ext))==rec['checks'][mode][field]
    for paint in ('steel','special'):
        with Image.open(root/(paint+'.png')) as im:
            assert im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255) and im.size==(768,768)
            box=im.getbbox();assert min(box[:2])>2 and max(box[2:])<766
    files=[('glb','model','Крупный план · основная отделка','steel.glb'),('lod','model','В походе · основная отделка','steel_lod.glb'),
           ('special','model','Вторая отделка','special.glb'),('special_lod','model','В походе · вторая отделка','special_lod.glb'),
           ('sculta','source','Исходник Sculta','raw.sculta'),('sculta_lod','source','Походная сборка Sculta','raw_lod.sculta'),
           ('raw','model','До доводки · раздельные части','raw.glb'),('raw_lod','model','До доводки · облегчённый вариант','raw_lod.glb'),
           ('recipe','source','Параметры, хват, контрольные суммы','recipe.json'),('master','master','Послойная сцена Blender','edit.blend'),
           ('icon','reference','Иконка · основная отделка','steel.png'),('icon_special','reference','Иконка · вторая отделка','special.png')]
    listing=[dict(slot=slot,role=role,label=label,path='Axe01/items/'+k+'/'+name) for slot,role,label,name in files]
    def add(slot,role,label,path):
        listing.append(dict(slot=slot,role=role,label=label,path='Axe01/'+path))
    add('hand','image','На искателе в Godot','frames/'+k+'_steel_near_3_front.png')
    add('handfar','image','В походе · 16 м','frames/'+k+'_steel_far_16_front.png')
    add('code','package','Конструктор и скрипты Blender','source/forge01.zip')
    add('actor','model','Мерка с точкой SOCKET, без оружия','figure/near.glb')
    add('actor_lod','model','Походная мерка с точкой SOCKET','figure/far.glb')
    add('proof','report','Проверка и ограничения','REVIEW.md')
    add('hand32','image','В походе · 32 м','frames/'+k+'_steel_far_32_front.png')
    add('neutral','image','Форма без окраски','frames/'+k+'_clay_solo.png')
    add('grip','image','В правой руке','frames/'+k+'_steel_grip_front.png')
    add('detail','image','В одном масштабе','frames/'+k+'_steel_solo.png')
    frames={f.name:sha(f) for f in (art/'frames').glob(k+'_*.png')}
    assert len(frames)==34
    for name in frames:
        with Image.open(art/'frames'/name) as im:
            assert im.size==((1080,1080) if name.endswith(('_solo.png','_outline.png')) else (608,364) if '_16_' in name or '_32_' in name else (860,916))
            im.verify()
    m={key.split('/')[1]:v for key,v in used.items() if key.startswith(k+'/')}
    assert set(m)=={'steel','steel_lod','special','special_lod'}
    for key,v in m.items():
        assert v['triangles']==rec['checks']['raw_lod' if key.endswith('_lod') else 'raw']['triangles'] and v['contact']>0
    proof=dict(pixels={a:b for a,b in read(qa/'coverage.json').items() if a.startswith(k+'_')},frame_sha256=frames,results=m,source=rec['checks'],times=read(qa/'run01'/(k+'.time.json')))
    save(root/'checks.json',proof)
    add('checks','source','Мерки и контроль кадров','items/'+k+'/checks.json')
    rev='v01'
    title=rec['title'];tag='E05-'+k
    v=dict(rev=rev,origin='Axe01 · Sculta 0.5.1 → Blender 5.2.1 → Godot 4.8',state='tested',rights='review',
          note=notes[k]+' Две отделки, общий хват с E02. Одна статическая поза на фигуре. Право выпуска, бой и анимация отдельно.',
          primary='glb',poster='icon',files=listing)
    entry=dict(slug=k,title=title,rev=rev,alias=tag,tier=rec['floor'],note=notes[k])
    return entry,v
def cli(*args):
    p=subprocess.run([sys.executable,'-I','-B','-X','utf8',str(lib),*map(str,args)],capture_output=True,encoding='utf-8')
    if p.returncode:raise ValueError(p.stdout[-360:]+p.stderr[-360:])
    return json.loads(p.stdout)
def admit(k,apply=False):
    row,v=assemble(k)
    title='Одноручный топор «'+row['title']+'»'
    cards=[read(p) for p in (lib.parent/'catalog').glob('DI-*.json')]
    seen=[c for c in cards if row['alias'].lower() in [s.lower() for s in c['aliases']] or c['title']==title]
    assert len(seen)<=1
    if seen:
        c=seen[0];assert row['alias'] in c['aliases'] and c['title']==title
        row['di']=c['id']
        old=next((x for x in c['versions'] if x['rev']==row['rev']),None)
        if old:
            assert {f['slot']:f['sha256'] for f in old['files']}=={f['slot']:sha(art.parent/f['path']) for f in v['files']}
            return row
        raise ValueError('Provide a new reviewed revision for '+c['id'])
    else:
        request=dict(id='auto',title=title,kind='gear',family='Топоры Устья',aliases=[row['alias']],
            tags=['E05','снаряжение','одноручное оружие','топор','Sculta','ярус '+row['tier']],links=[dict(to='DI-0097',note='Общая примерочная фигура из v02, слоты actor и actor_lod. Оружие собрано заново.')],version=v)
    path=qa/(k+'_card.json')
    save(path,request)
    test=cli('register',path)
    if test['same_content']:raise ValueError('Duplicate '+str(test['same_content']))
    print(k,'proposed',test['proposed']['ref'],test['proposed']['triangles'],flush=True)
    if apply:
        result=cli('register',path,'--apply')
        assert result['applied'] and result['proposed']['file']==v['files'][0]['path']
        row['di']=result['proposed']['ref'].split('@')[0]
    return row
def index():
    rows=[]
    for k in order:
        row=admit(k,True)
        rows.append(row)
    assert len({r['di'] for r in rows})==3
    save(here/'catalog.json',dict(default='ples',items=rows))
    (art/'catalog.json').write_bytes((here/'catalog.json').read_bytes())
    print('LINKED',[(i['slug'],i['di'],i['rev']) for i in rows])
if __name__=='__main__':
    if sys.argv[1:]==['--apply']:index()
    elif sys.argv[1:]==['--check']:
        for k in order:assemble(k)
    else:
        for k in order:
            admit(k)
