"""Build a local side-by-side review of the two instructions, including abstentions."""
import base64,io,re,sys
from pathlib import Path
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from gallery import esc,img,table
from pack import read,slots,images

root=Path('outputs/vision-skill03')
run=Path('outputs/ustye-five01')
data=read(here/'scores.json')
keys=read(run/'control.json')
items=read(run/'items.json')
arms={'base':'Прежняя','trial':'Кандидат'}
reports={a:read(root/a/'direct.json') for a in arms}
layout=(here.parent/'layout.html').read_text(encoding='utf-8').split('<h1>')[0]
page=[layout.replace('<title>Устье · Проверка четырёх видов','<title>Устье · Две инструкции'),
      '<h1>Как меняется оценка</h1>',
      '<p>Один лист на предмет, две независимые сессии официального DeepSeek. В каждой паре менялась инструкция. Ключ от 20 декабря обоим оценщикам неизвестен.</p>',
      '<div class="scroll">',table([(arms[a],data[a]['counts']) for a in arms]),'</div>',
      '<p>Нажмите на изображение для увеличения. У каждого вида приведены контрольный вердикт и оба ответа. Включите фильтр, чтобы оставить только расхождения с ключом или между версиями.</p>',
      '<style>main:has(#filter:checked) .same{display:none}main:has(#filter:checked) article:not(:has(.diff)){display:none}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr))}section>div{max-width:460px}label{cursor:pointer;color:#f3cd95}input{accent-color:#e4b66a}</style>',
      '<label><input id="filter" type="checkbox"> Только расхождения</label>']
for obj in items:
    k=obj['id']
    title=esc(obj['name'])
    page.append(f'<article><h3>{title}</h3><p>Ключ · {esc(keys[k][1])}</p><section>')
    for i,view in enumerate(('Анфас','Первый профиль','Оборот','Второй профиль')):
        grades=[keys[k][0][i]]+[reports[a][k]['grade'][i] for a in arms]
        cls='same' if len(set(grades))==1 else 'diff'
        image=Image.open(images/(run.name+'_'+k)/'turn'/f'View_{i+1:05}_.png')
        page.append(f'<div class="{cls}">'+img(image,obj['name']+' · '+view)+f'<h4>{view}</h4>')
        page.append('<p>'+esc(obj['criteria'][[0,1,2,1][i]])+'</p>')
        for label,g in zip(['Ключ',*arms],grades):
            name=arms.get(label,label)
            word={'P':'Принято','X':'Ошибка','U':'Неясно'}[g]
            page.append(f'<div class="verdict">{name}<strong class="{g}">{word}</strong></div>')
            if label in arms:
                page.append('<p>'+esc(reports[label][k]['why'][i])+'</p>')
        page.append('</div>')
    page.append('</section></article>')
rotation=read(root/'rotation.json')
turn=read(here/'rotation-scores.json')
page.append('<h2>Проверка поворота на 90°</h2><p>Дополнительная проба после раскрытия оценок. Четыре пропущенные ошибки и четыре исправных профиля. Эти ответы в верхнюю таблицу не входят.</p><section>')
for key,row in rotation.items():
    dataset='gearblind02' if key=='greave' else run.name
    title=next(o['name'] for o in read(Path('outputs')/dataset/'items.json') if o['id']==key)
    for i,slot in enumerate(('L','R')):
        pic=Image.open(images/(dataset+'_'+key)/'turn'/f'View_{2+2*i:05}_.png')
        page.append('<div>'+img(pic,title+' · '+slot)+'<h4>'+esc(title)+' · '+slot+'</h4>')
        for label,g in [('Ключ',turn['expected'][key][i]),('Поворот',row['grade'][i])]:
            word={'P':'Принято','X':'Ошибка','U':'Неясно'}[g]
            page.append(f'<div class="verdict">{label}<strong class="{g}">{word}</strong></div>')
        page.append('<p>'+esc(row['lines'][i][4:])+'</p></div>')
page.append('</section><footer>Фиксированный архивный ключ оценивает совпадение решений. В отдельных случаях он учитывает согласованность силуэтов, которая не полностью описана в тексте критерия.</footer></main></body></html>')
html='\n'.join(page)
pics=re.findall('src="data:image/jpeg;base64,([^"]+)"',html)
assert len(pics)==28 and html.count('class="verdict"')==76
for p in pics:
    with Image.open(io.BytesIO(base64.b64decode(p,validate=True))) as im:
        im.load()
        assert im.size==(1024,1024)
(root/'review.html').write_text(html,encoding='utf-8')
print(len(pics),'pictures, 76 decisions,',html.count('class="diff"'),'main views with disagreements')
