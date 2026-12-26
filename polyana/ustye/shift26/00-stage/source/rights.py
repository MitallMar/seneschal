"""Rebuild the local source and review inventory. No uploads, no service requests."""
from pathlib import Path
import csv,hashlib,struct,json,re,sys,datetime
root=Path(__file__).resolve().parents[2]
stage=root/'00-stage'
rev=root/'90-review'
master=Path(sys.argv[1])
def read(p):return p.read_text(encoding='utf-8-sig')
def rel(p):return p.relative_to(root).as_posix()
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
raw=list(csv.reader(read(master).splitlines(),delimiter=';'))
hdr=raw[0]
rows={a[0]:a for a in raw[1:]}
assert len(hdr)==25 and len(rows)==83
for a in rows.values():
    a[5]='Отложено' if a[3] in ('Резерв','Концепция') else 'Не передано'
    a[24]='Смена приоритета в пользу шести боевых семейств. Не включено в итоговые показатели.'
urls=dict(ai='https://openai.com/policies/terms-of-use/',cc='https://polyhaven.com/license',gd='https://docs.godotengine.org/en/stable/about/complying_with_licenses.html',steam='https://partner.steamgames.com/doc/gettingstarted/contentsurvey?language=russian',pix='https://huggingface.co/Comfy-Org/Pixal3D',tex='https://huggingface.co/GameAsset-dev/GameAsset-Tex-4B')
def put(code,obj,kind,p,inputs='',status='Принято',tool='Blender 5.2.1',src='Мастерская «Доли искателя»',mode='geom',evidence=None,edit='',note='',attrib='',screen='Проверено',stamp=None):
    assert p.is_file() and p.stat().st_size>0,p
    if evidence is None:evidence=p.parent/'READY.md'
    if not evidence.is_file():evidence=rev/'RIGHTS.md'
    a=rows.get(code,[code,obj,kind,'Смена I','','']+['']*19)
    if a[6]:raise ValueError(code)
    terms={
       'image':('Схема и задание проекта. Проверить права на все референсы','Условия OpenAI для применимого аккаунта',urls['ai'],'Предгенерация, если рисунок идёт в игру','Сверить аккаунт, входы, сходство и описание в Steam'),
       'geom':('Модели мастерской по авторским схемам и рисункам смены','Собственная геометрия, работа с помощью Codex',urls['steam'],'Проверить вклад ИИ в конечную модель','Сверить цепочку рисунков до отбора в игру'),
       'manual':('Процедурный источник проекта','Собственное построение с помощью Codex',urls['steam'],'Сверить конечный состав','Проверить права проекта и выпускную сборку'),
       'cc':('Карты Poly Haven','CC0 1.0 для ассетов',urls['cc'],'Входная карта','Условия сверены для этой карты'),
       'control':('Внутренняя проба по четырём исходникам','Отдельные лицензии на веса, декодеры и DINOv3/NAF',urls['pix'],'Вне поставки','Только для сравнения'),
       'trial':('Внутренняя проба по ручной UV и рисунку','GameAsset-Tex-4B и Klein 4B, условия узлов отдельно',urls['tex'],'Вне поставки','Только для сравнения'),
       'archive':('Архив авторского проекта','Происхождение сверять по исходному опыту',urls['gd'],'Ранее созданный компонент','Архивная мерка, без допуска в игру'),
       'scene':('Комбинация материалов по ведомости','Локальный этюд, лицензия движка учитывается отдельно',urls['gd'],'Проверить при публикации кадров','Внутренний показ')
    }
    rights,tariff,url,ai,clear=terms[mode]
    a[5:]=[status,rel(p),inputs,sha(p),src,rights,tool,tariff,stamp or '26.12.2026',url,rel(evidence),edit,attrib,ai,clear,screen,'','','0 дополнительных платежей',note]
    assert len(a)==25
    rows[code]=a
def pack(who,code,step,ver='v01'):return root/who/'ready'/code/step/ver
art='10-art'
rig='20-motion'
loc='30-local'
files=['01_front.png','02_nose_left.png','03_back.png','04_nose_right.png']
animals=['Осыпник','Скребок','Перевозчик','Кружник','Плотовик','Борзая']
for i,obj in enumerate(animals):
    code=f'F{i+1:02}'
    for j,key in enumerate(files):
        ix=f'{code}-V{j+1:02}'
        put(ix,obj,'Исходный вид',pack(art,code,'виды')/key,code+' · описание, мерки и собственная схема',mode='image',tool='OpenAI image_gen в Codex',edit='Отдельный ракурс, регистрация по опоре, вырезание альфы',note='Вход v01')
        if i<3:
            put(ix+'-B',obj,'Версия для галереи',pack(art,code,'виды','v02')/key,ix,mode='image',tool='OpenAI image_gen и техническая сборка C#',edit='Исправлена прозрачность бликов',note='Показ. Не заменяет вход v01')
    if i==5:
        for suffix in ['M','T','R','A','GLB']:
            a=rows[f'{code}-{suffix}'];a[5]='Архив вместо новой модели';a[24]='Взяты ранние фигуры hound и brute из Action01. Отдельная модель по этой версии рисунков не создавалась.'
        break
    d=pack(rig,code,'движение','v02' if i<2 else 'v01')
    views=', '.join(f'{code}-V{k:02}' for k in range(1,5))
    if i==2:views+=', F01-M, F01-R'
    if i==3:views+=', F04-W01, F04-W02, G04'
    if i==4:views+=', F05-P01, F05-P02, F05-P03'
    role='Фоновая фауна' if i in (1,3) else ('Сцена на берегу' if i==4 else 'Первичная модель')
    for suffix,title,inputs in [('M','Сетка',views),('R','Арматура',code+'-M'),('A','Клипы',code+'-R')]:
        put(code+'-'+suffix,obj,title,d/(code+'.blend'),inputs,role,edit='Скрипт построения, ручная кинематика, проверка веса и поз')
    base=pack(loc,code,'материал','v02' if i==0 else 'v01') if i<3 else d
    put(code+'-T',obj,'Окраска',base/(code+'.glb'),code+'-M, '+views,role,edit='Материал на UV' if i<3 else 'Вершинная окраска',note='Файл содержит весь материал вместе с телом.')
    put(code+'-GLB',obj,'Подвижная версия',base/(code+'.glb'),', '.join(code+'-'+s for s in ['M','R','A','T']),role,tool='Blender 5.2.1 → Godot 4.8',edit='Проверка после импорта')
    if i<3:
        for m in ['BaseColor','Normal','ORM']:
            put(code+'-'+m,obj,m,base/(m+'.png'),code+'-M, '+views,role,tool='Собственная генерация карт',edit='Процедурная карта по атласу',note='Раскладка каналов по карточке материала.')
    if i<2:
        b=pack(loc,code,'объём')
        put(code+'-PIX',obj,'Контрольный объём',b/('clean/F01_clean.glb' if not i else 'F02_dense.glb'),views,'Отклонено',tool='ComfyUI 0.49.1 · Pixal3D Multi-View INT8',mode='control',evidence=b/'READY.md',note='Разрыв клешни' if not i else 'Раздвоение хвоста')
for part,code,dname in [('W','F04','крыло'),('P','F05','выводок')]:
    for k,f in enumerate(sorted(pack(art,code,dname).glob('0?.png'))+sorted(pack(art,code,dname).glob('0?_*.png'))):
        put(f'{code}-{part}{k+1:02}',animals[int(code[1:])-1],dname,f,code+' и собственные схемы',tool='C#' if 'axes' in f.name else 'OpenAI image_gen',mode='manual' if 'axes' in f.name else 'image')
for i in [1,2]:
    code=f'S{i:02}';d=pack(art,code,'лист')
    put(code,code,'Лист',d/(code+'.png'),'F01–06, фигура человека, матёрая борзая' if i==1 else 'F01, F03, F05, F05-P04, сцена развилки',tool='OpenAI image_gen и сборка C#',mode='image',edit='Общая шкала, компоновка, легенда')
    for p in list(d.glob('0?_*.png'))+list(d.glob('Silhouettes.png')):
        put(code+'-'+p.stem,code,'Рисунок к листу',p,'Входы см. '+code,tool='OpenAI image_gen и сборка C#',mode='image',edit='См. легенду листа')
rows['S03'][5]='Только два эскиза'
rows['S03'][24]='Серия отложена по уточнению задания. Нет приёмки полного листа.'
for q in pack(art,'S03','эскизы').glob('0?_*.png'):
    put('S03-'+q.stem,'Галереи II','Разведочный рисунок',q,'Эскиз второго яруса','Отложено',tool='OpenAI image_gen',mode='image',screen='Не входило в приёмку')
for i in range(1,7):
    code=f'G0{i}';b=stage/'assets'/('stone01' if i<4 else 'stone02')
    put(code,code,'Камень',b/(code+'.glb'),'Собственные процедурные профили',mode='manual',edit='В стенде использованы также карты Rock Face 03 и Rocky Trail',evidence=b/'stones.json')
put('B01','Свес','Опора',stage/'assets/stone02/B01.glb','Собственные профили и мерка F02',mode='manual',evidence=stage/'assets/stone02/stones.json')
for i in range(1,5):
    code=f'C0{i}'
    d=pack(loc,code,'объём')
    g=d/(code+'.glb')
    put(code,code,'Предмет',g,'Скрипт kit и собственная генерация карт tiles',mode='manual',edit='Съёмные части и состояния в отдельном стенде')
    buf=g.read_bytes()
    n=struct.unpack_from('<I',buf,12)[0];j=json.loads(buf[20:20+n])
    for number,img in enumerate(j.get('images',[])):
        key=code+'-IMG'+str(number)
        put(key,rows[code][1],'Встроенная карта '+img.get('name',str(number)),g,code+' · tiles.py',mode='manual',note=f'GLB images[{number}]. Хеш ниже относится к извлечённой из буфера карте.')
        v=j['bufferViews'][img['bufferView']];start=n+28+v.get('byteOffset',0)
        rows[key][8]=hashlib.sha256(buf[start:start+v['byteLength']]).hexdigest()
        rows[key][6]+=f'#images/{number}'
catalog=json.loads(read(stage/'source/species.json'))
for i,f in enumerate(catalog):
    b=pack([art,art,rig,art,loc,loc][i],('K00' if i==0 else f['id']),'семейство')
    for j,k in enumerate(f['kinds']):
        p=b/(('K' if i==0 else '')+f'{j+1:02}.png')
        put(f['id']+f'-{j+1}',k[0],'Рисунок боевой формы',p,'BESTIARY.md, собственные схемы, принятые опоры данного семейства',tool='OpenAI image_gen в Codex',mode='image',edit='Самостоятельная иллюстрация и подготовка альфы',note=k[1])
    if not i:put('HUMAN','Искательница','Шкала 1,75 м',b/'person.png','Собственная фигура S01',mode='image',tool='OpenAI image_gen')
for tag,label,src,dep in [
    ('K01','Осыпник',pack(loc,'K01','засада')/'K01.glb','F01-M, F01-R, F01-A, K01-CAMO, K01-MOTION'),
    ('M3','Таран',pack(rig,'M3','таран')/'M3.glb','M3-1'),
    ('M4','Накрыватель',stage/'assets/sail02/M4.glb','M4-2'),
    ('M5','Петля',pack(rig,'M5','петля')/'M5.glb','M5-1'),
    ('M6','Хлопун',pack(loc,'M6','хлопун')/'M6.glb','M6-1')]:
    put(tag+'-MODEL',label,'Боевая модель и движение',src,dep,tool='Blender 5.2.1 → Godot 4.8',edit='Рабочая геометрия и анимация',evidence=rev/'M4/накрыватель-v01.md' if tag=='M4' else None)
put('K01-CAMO','Осыпник','Маскировочная окраска',pack(loc,'F01','засада')/'F01.glb','F01-M, F01-T',tool='Процедурные карты',edit='Маскировка и скрытый скол')
put('K01-MOTION','Осыпник','Кинематика засады',pack(rig,'K01','засада')/'K01.blend','F01-M, F01-R, F01-A',edit='Поза у грунта, взвод и удар')
for name in ['BaseColor','Normal','ORM']:
    put('K01-'+name,'Осыпник',name,pack(loc,'K01','засада')/(name+'.png'),'K01-CAMO, K01-MOTION',tool='Процедурные карты')
base=pack(loc,'F01','сравнение')
for name in ['BaseColor.png','Normal.png','ORM.png','F01.glb']:
    put('T4-'+name,'Проба GameAsset','Контрольный материал',base/'B'/name,'F01-V01, F01-M, UV v01','Отклонено',tool='GameAsset-Tex-4B и сборка материала',mode='trial',evidence=base/'control/PROVENANCE.md',note='Проба щита. В рабочей окраске нет карт GameAsset.')
for folder in ['art/rock_face_03','materials']:
    for p in (stage/'Stand01'/folder).glob('*.jpg'):
        key=p.name
        author='Dario Barresi, Rico Cilliers' if 'rock_face' in key else ('Amal Kumar' if 'rocky_trail' in key else 'Dario Barresi')
        put('PH-'+p.stem,key,'Карта',p,'Concept01 · '+key,mode='cc',src='Poly Haven · '+author,tool='Копия карты 1K',attrib=author,stamp='Архив до 26.12.2026',note='https://polyhaven.com/a/'+re.split('_(diff|rough|ao|nor_gl)_',p.stem)[0])
for folder in ['rocks','actors','props','people']:
    for p in sorted((stage/'Stand01'/folder).glob('*.glb')):
        put('ARCH-'+p.stem,p.stem,'Архивная модель',p,'Action01' if folder=='actors' else 'Две зарубки','Архив стенда',mode='archive',tool='Godot 4.8',stamp='Архив до 26.12.2026',screen='В комплекте стенда, не все фигуры показаны')
for p in (stage/'Motion').rglob('*.mp4'):
    if p.parent.name=='Motion' and p.stem in ('F02','F03','pair'):continue
    put('MP-'+p.parent.name+'-'+p.stem,p.stem,'Видео',p,'Этюд · '+p.stem+' · исходники по каталогу','Для просмотра',tool='Godot 4.8 и FFmpeg',mode='scene',edit='Отдельная постановка, звук отключён')
for code,filename in [('ALL','lineup.png'),('SIL','silhouettes.png')]:
    put(code,'Первый ярус','Сводный лист',rev/filename,'M1–M6, 19 рисунков, мерка человека',mode='image',tool='Вёрстка в браузере',edit='Сопоставление масштабов и форм')
# Record time once per pack. Concurrent work must not be added as wall time.
for code,minutes,seconds in [
    ('F01-V01',4.9,111),('F02-V01',3.1,117),('F03-V01',None,118),('F04-V01',None,163),('F04-W01',None,62),
    ('F05-V01',None,121),('F05-P01',None,96),('F06-V01',None,176),('S01',3.4,60),('S02',None,277),('S03-01_arches',None,73),
    ('M1-1',10,223),('M2-1',3.5,196),('M3-1',2.7,163.3),('M4-1',3.6,92),('M5-1',2,156.3),('M6-1',1.5,179.42),
    ('K01-MOTION',7,None),('K01-CAMO',5,None),('K01-MODEL',1,None),('M3-MODEL',8,None),('M5-MODEL',8.5,None),('M6-MODEL',6,None),
    ('F01-PIX',9,130.62),('F02-PIX',2.5,80.58),('T4-F01.glb',None,134.75),
    ('C01',6,None),('C02',2,None),('C03',1.5,None),('C04',2,None)]:
    a=rows[code]
    a[21]='' if minutes is None else str(minutes).replace('.',',')
    a[22]='' if seconds is None else str(round(seconds/60,4)).replace('.',',')
    a[24]=(a[24]+' Время всей партии один раз. Активные минуты оценочные.').strip()
for a in rows.values():
    if not a[6] and a[5]=='Не передано':a[5]='Отложено'
    assert len(a)==25
    for value in a:assert not value.startswith(('=','+','@')),(a[0],value)
with (rev/'ART-I-RIGHTS.csv').open('w',encoding='utf-8-sig',newline='') as h:
    writer=csv.writer(h,delimiter=';');writer.writerow(hdr);writer.writerows(rows.values())
print('Entries',len(rows),'identified',sum(bool(a[6]) for a in rows.values()),'unique keys',len(set(rows)))
