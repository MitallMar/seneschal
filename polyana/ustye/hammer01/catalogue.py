"""Only admit checked Hammer01 assets. No guessing new numbers, no silent replacement."""
from pathlib import Path
import json,sys,hashlib,subprocess
from PIL import Image
here=Path(__file__).resolve().parent
lib=here.parent/'library/library.py'
art=Path('C:/Polyana/Dolya/art/Hammer01')
qa=Path('C:/Polyana/_work/Ustye/Hammer01')
order=('brus','barrel','ledge','svod','svod2','fork','wave')
notes=dict(brus='Прямой боёк со скошенными углами и короткий обух.',
           barrel='Стянутый обручами двойной молот с круглыми бойками.',
           ledge='Глубоко опущенный боёк и пара ступеней к узкому обуху.',
           svod='Узкая арка. Исходный параметр пролёта 96 мм.',
           svod2='Широкая арка. При изменении пролёта до 142 мм опоры и крепления перестроены вместе с дугой.',
           fork='Два прямоугольных бойка с открытой выемкой.',
           wave='Загнутая спинка с тёмным гребнем и округлой пяткой.')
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
    files=[('glb','model','Крупный план · сталь','steel.glb'),('lod','model','В походе · сталь','steel_lod.glb'),
           ('special','model','Особая отделка','special.glb'),('special_lod','model','В походе · особая отделка','special_lod.glb'),
           ('sculta','source','Исходник Sculta','raw.sculta'),('sculta_lod','source','Походная сборка Sculta','raw_lod.sculta'),
           ('raw','model','До доводки · раздельные части','raw.glb'),('raw_lod','model','До доводки · облегчённый вариант','raw_lod.glb'),
           ('recipe','source','Параметры, хват, контрольные суммы','recipe.json'),('master','master','Послойная сцена Blender','edit.blend'),
           ('icon','reference','Иконка · сталь','steel.png'),('icon_special','reference','Иконка · особая отделка','special.png')]
    listing=[dict(slot=slot,role=role,label=label,path='Hammer01/items/'+k+'/'+name) for slot,role,label,name in files]
    def add(slot,role,label,path):
        listing.append(dict(slot=slot,role=role,label=label,path='Hammer01/'+path))
    add('hand','image','На искателе в Godot','frames/'+k+'_special_near_3_front.png')
    add('handfar','image','В походе · 16 м','frames/'+k+'_steel_far_16_front.png')
    add('code','package','Конструктор и скрипты Blender','source/forge01.zip')
    add('actor','model','Мерка с точкой SOCKET, без оружия','figure/near.glb')
    add('actor_lod','model','Походная мерка с точкой SOCKET','figure/far.glb')
    add('proof','report','Проверка и ограничения','REVIEW.md')
    frames={f.name:sha(f) for f in (art/'frames').glob(k+'_*.png')}
    assert len(frames)==16
    for name in frames:
        with Image.open(art/'frames'/name) as im:
            assert im.size==((860,916) if '_3_' in name else (608,364))
            im.verify()
    m={key.split('/')[1]:v for key,v in used.items() if key.startswith(k+'/')}
    assert set(m)=={'steel','steel_lod','special','special_lod'}
    for key,v in m.items():
        assert v['triangles']==rec['checks']['raw_lod' if key.endswith('_lod') else 'raw']['triangles'] and v['contact']>0
    proof=dict(frame_sha256=frames,results=m,source=rec['checks'],times=read(qa/'run01'/(k+'.time.json')))
    save(root/'checks.json',proof)
    add('checks','source','Мерки и контроль кадров','items/'+k+'/checks.json')
    rev='v02' if k=='svod2' else 'v01'
    title=rec['title'];tag='E31-'+rec['shape']
    v=dict(rev=rev,origin='Hammer01 · Sculta 0.5.1 → Blender 5.2.1 → Godot 4.8',state='tested',rights='review',
          note=notes[k]+' Два материала, общий хват с E02. Одна статическая поза на фигуре. Право выпуска, бой и анимация отдельно.',
          primary='glb',poster='icon',files=listing)
    entry=dict(slug=k,title=title,rev=rev,alias=tag,tier=rec['tier'],note=notes[k])
    return entry,v
def cli(*args):
    p=subprocess.run([sys.executable,'-I','-B','-X','utf8',str(lib),*map(str,args)],capture_output=True,encoding='utf-8')
    if p.returncode:raise ValueError(p.stdout[-360:]+p.stderr[-360:])
    return json.loads(p.stdout)
def admit(k,apply=False):
    row,v=assemble(k)
    title='Одноручный молот «'+row['title']+'»'
    cards=[read(p) for p in (lib.parent/'catalog').glob('DI-*.json')]
    seen=[c for c in cards if row['alias'].lower() in [s.lower() for s in c['aliases']] or c['title']==title]
    assert len(seen)<=1
    if seen:
        c=seen[0];assert row['alias'] in c['aliases'] and c['title']==title
        row['di']=c['id']
        old=next((x for x in c['versions'] if x['rev']==row['rev']),None)
        if old:
            assert old['files'][0]['sha256']==sha(art.parent/v['files'][0]['path'])
            return row
        assert k=='svod2' and c['current']=='v01'
        request=dict(id=c['id'],version=v)
    else:
        if k=='svod2':raise ValueError('Register svod before svod2')
        request=dict(id='auto',title=title,kind='gear',family='Молоты Устья',aliases=[row['alias']],
            tags=['E31','снаряжение','одноручное оружие','молот','Sculta','ярус '+('I'*row['tier'])],links=[],version=v)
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
    assert len({r['di'] for r in rows})==6 and rows[3]['di']==rows[4]['di']
    ref=rows[4]['di']+'@v02'
    c=read(lib.parent/'catalog'/(rows[4]['di']+'.json'))
    if c['current']=='v01':
        assert cli('use',ref)['current']==ref and cli('use',ref,'--apply')['current']==ref
    else:assert c['current']=='v02'
    save(art/'catalog.json',dict(default='svod2',items=rows))
    print('LINKED',[(i['slug'],i['di'],i['rev']) for i in rows])
if __name__=='__main__':
    if sys.argv[1:]==['--apply']:index()
    elif sys.argv[1:]==['--check']:
        for k in order:assemble(k)
    else:
        for k in order:
            if k!='svod2':admit(k)
