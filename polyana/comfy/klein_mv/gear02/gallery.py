"""One local HTML file with all four versions, camera-by-camera comparison and decisions."""
from pathlib import Path
import base64,io,json,re,sys
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'direct'))
from gallery import esc,img
from pack import read
root=Path('outputs/gear07b')
base=Path('outputs/gear07a')
items=read(base/'items.json')
original=read(base/'control.json')
first=read(Path('outputs/gear07a-review/direct.json'))
keys=read(here/'control.json')
scores=read(here/'scores.json')
layout=(here.parent/'direct/layout.html').read_text(encoding='utf-8').split('<h1>')[0]
page=[layout.replace('21.12.2026','22.12.2026').replace('Проверка четырёх видов','Снаряжение · три попытки'),
'''<style>
section{grid-template-columns:repeat(4,1fr);margin:14px 0}
section>div:first-child{max-width:none;grid-column:auto}
.row{padding:10px 0 15px;border-top:1px solid #51615b}
.row p{max-width:95ch}.row h4{margin-top:0}
.pick{color:#f7d8a2;font-size:14px}.advice{color:#9fe0c6}
nav{margin:18px 0}main:has(#short:checked) .extra{display:none}
label{cursor:pointer;color:#efc088}input{accent-color:#ffc47a}
details p{max-width:90ch}.score{color:#c3d6c8;display:block;margin:10px 0}
@media(max-width:900px){section{grid-template-columns:repeat(2,1fr)}}
@media(max-width:480px){section{grid-template-columns:1fr}}
</style>
<h1>Семь предметов · три попытки</h1>
<p>DeepSeek выбирал анфас, способ поворота и текст для каждого шага. Codex оценил все листы до чтения итоговых решений. Ни один комплект не готов к передаче в 3D.</p>
<p>Отключите фильтр для просмотра всех попыток. Нажмите на изображение, чтобы увеличить. В строках оценок порядок слева направо — анфас, первый профиль, оборот, второй профиль. P — признак выполнен, X — нарушение, U — неясно.</p>
<label><input id="short" type="checkbox" checked> Только исходные листы и лучшие варианты по выбору Codex и DeepSeek</label>
<nav>''']
for row in items:page.append(f'<a href="#{row["id"]}">{esc(row["name"])}</a>')
page.append('</nav><p>Номер 0 обозначает исходник. Лучший вариант может всё ещё содержать ошибки.</p>')
def version(n):return 'исходник' if n==0 else 'попытка '+str(n)
names=['Анфас','Первый профиль','Оборот','Второй профиль']
fronts={'NEW':'новый анфас','KEEP':'сохранён анфас','FLIP':'отражение по вертикали','EDIT':'изменён анфас'}
methods={'KLEIN':'Klein Edit','MV':'MV-Adapter','PATCH':'локальная правка'}
w=250
board=Image.new('RGB',(5*w+36,len(items)*(w+36)+64),'#141c1b')
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
draw=ImageDraw.Draw(board)
for x,name in enumerate(['Исходный анфас',*names]):
    draw.text((18+x*w,10),name,font=font,fill='#e8bd81')
for i,row in enumerate(items,1):
    k=row['id']
    d=root/f'case{i}'
    c=keys[k]
    s=scores['items'][k]
    title=esc(row['name'])
    page.append(f'<article id="{k}"><header><span>0{i} / 07</span><h3>{title}</h3><a href="#top">Наверх ↑</a></header>')
    page.append('<p>'+esc(row['condition'])+' '+esc(row['read'])+'</p>')
    page.append('<p class="pick">Codex — '+version(c['best'])+'　·　DeepSeek — '+version(s['deepseek'])+'</p>')
    page.append('<p class="advice">Доработка · '+esc(c['next'])+'</p>')
    page.append('<details><summary>Что проверялось</summary>'+''.join('<p>'+esc(v)+'</p>' for v in row['criteria'])+'</details>')
    y=44+(i-1)*(w+36)
    draw.text((18,y),row['name']+'   /   Codex · '+version(c['best'])+'      DeepSeek · '+version(s['deepseek']),font=font,fill='#edf0df')
    for n in range(4):
        path=d/f'v{n}'
        if n:
            info=s['versions'][n-1]
            command=read(path/'command.json')['plan']
            audit=read(path/'decision.json')['details']['audit']
            pipeline=fronts[info['front']]+' от v'+str(info['source'])+' · '+methods[info['method']]
            note=c['notes'][n-1]
            score=info['grade']
        else:
            audit=first[k]['audit']
            pipeline='Klein → MV-Adapter'
            note=original[k]['note']
            score=original[k]['grade']
        flag=' extra' if n not in (0,c['best'],s['deepseek']) else ''
        label=' · '.join([p for p,choice in [('Codex',c['best']),('DeepSeek',s['deepseek'])] if choice==n])
        page.append(f'<div class="row{flag}"><header><h4>{version(n).capitalize()} · {pipeline}</h4><b class="pick">{label}</b></header><section>')
        pic=Image.open(path/'views.png').convert('RGB')
        for j,slot in enumerate('FLBR'):
            x1,y1=1024*(j%2),1024*(j//2)
            tile=pic.crop((x1,y1,x1+1024,y1+1024))
            page.append('<div>'+img(tile,title+' · '+version(n)+' · '+names[j])+'<div class="score">'+names[j]+' · '+score[j]+' / '+audit['views'][slot]['grade']+'</div><details><summary>DeepSeek</summary>'+esc(audit['views'][slot]['observed'])+'</details></div>')
            if (n==0 and j==0) or n==c['best']:
                small=tile.resize((w-6,w-6),Image.Resampling.LANCZOS)
                if n==0 and j==0:board.paste(small,(18,y+28))
                if n==c['best']:board.paste(small,(18+(j+1)*w,y+28))
        page.append('</section><p>Codex · '+esc(note)+'</p>')
        if n:
            page.append('<p>DeepSeek · '+esc(audit['action'])+'　/　Контроллер · '+esc(info['route'])+'</p>')
            page.append('<details><summary>Почему выбран этот ход и что осталось</summary><p>'+esc(command['reason'])+'</p>')
            for defect in audit['defects']:page.append('<p>'+esc(defect['slot']+' · '+defect['what'])+'</p>')
            page.append('</details>')
        page.append('</div>')
    page.append('</article>')
page.append('<footer>Оценки под рисунком даны в порядке Codex / DeepSeek. REBUILD — нужна пересборка. RECHECK — требуется повторная проверка из-за формата ответа. После третьей попытки новые задания не запускались.</footer></main></body></html>')
html='\n'.join(page)
pics=re.findall('src="data:image/jpeg;base64,([^"]+)"',html)
assert len(pics)==112 and html.count('<article')==7
for p in pics:
    with Image.open(io.BytesIO(base64.b64decode(p,validate=True))) as im:
        im.load()
        assert im.size==(1024,1024)
(root/'review.html').write_text(html,encoding='utf-8')
board.save(root/'selection.jpg',quality=96,subsampling=0)
print(len(pics),'images')
