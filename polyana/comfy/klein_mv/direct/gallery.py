"""Self-contained local gallery. Embed only image pixels and reviewed descriptions."""
import base64,html,io,sys
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pack import read,here,images,slots
from score import score

def esc(s):
    return html.escape(str(s),quote=True)

def img(pic,title):
    stream=io.BytesIO()
    pic=pic.convert('RGB')
    pic.info.clear()
    pic.save(stream,'JPEG',quality=94,subsampling=0)
    src=base64.b64encode(stream.getvalue()).decode('ascii')
    return f'<button aria-label="{esc(title)}"><img alt="{esc(title)}" loading="lazy" src="data:image/jpeg;base64,{src}"></button>'

def grade(letter):
    word={'P':'Есть','X':'Ошибка','U':'Неясно'}[letter]
    return f'<strong class="{letter}">{word}</strong>'

def table(rows):
    page='<table><thead><tr><th>Серия · метод</th><th>Найдено</th><th>Ложные тревоги</th><th>Ошибочные допуски</th><th>Без решения</th></tr></thead><tbody>'
    for label,c in rows:
        page+=f'<tr><td>{label}</td><td>{c["XX"]} из {c["XX"]+c["XP"]+c["XU"]}</td><td>{c["PX"]}</td><td>{c["XP"]}</td><td>{c["PU"]+c["XU"]}</td></tr>'
    return page+'</tbody></table>'

def build():
    root=Path('outputs')
    current=root/'gearblind02'
    scores={s:score(root,s) for s in ('new','old')}
    assert scores==read(here/'scores.json')
    old=scores['old']['counts']
    rows=[('Новая · Direct',scores['new']['counts']['Direct']),('Архив · Direct',old['Direct']),
          ('Архив · Molmo + Sail',old['grade']),('Архив · Molmo + Sail после уточнений',old['recheck'])]
    page=[(here/'layout.html').read_text(encoding='utf-8'),'<div class="scroll">',table(rows),'</div>']
    notes=read(here/'edits.json')
    assert set(notes)==set(read(here/'old-fix.json'))|set(read(here/'new-fix.json'))
    for series,dirname,label in [('new','gearblind02','Новая серия'),('old','gearblind01','Повтор на архиве')]:
        run=root/dirname
        edited='gearfix02' if series=='old' else dirname
        fixes=read(root/edited/'fix.json')
        seq=read(run/'items.json')
        control=read(run/'control.json')
        direct=read(root/'gearblind02-packets'/series/'direct.json')
        page.append(f'<h2 id="{series}">{label}</h2><nav>')
        for obj in seq:
            page.append(f'<a href="#{obj["id"]}">{esc(obj["name"])}</a>')
        page.append('</nav>')
        for n,obj in enumerate(seq,1):
            key=obj['id']
            name=obj['name']
            folder=images/(dirname+'_'+key)
            page.append(f'<article id="{key}"><header><span>0{n} / 05</span><h3>{esc(name)}</h3><a href="#top">Наверх ↑</a></header><section>')
            page.append('<div>'+img(Image.open(folder/'text/text_00001_.png'),name+' · Klein')+'<h4>Концепт Klein</h4><p>'+esc(obj['source'])+'</p></div>')
            for i,view in enumerate(('Анфас','Первый профиль','Оборот','Второй профиль')):
                pic=Image.open(folder/'turn'/f'View_{i+1:05}_.png')
                crit=obj['criteria'][[0,1,2,1][i]].split('—')[-1].strip()
                page.append('<div>'+img(pic,name+' · '+view)+f'<h4>{view}</h4><p>{esc(crit)}</p>')
                for who,report in [('Codex',control),('DeepSeek',direct)]:
                    row=report[key]
                    page.append(f'<div class="verdict">{who} {grade(row["grade"][i])}</div><p>{esc(row["why"][i])}</p>')
                if series=='old':
                    page.append('<div class="verdict">Molmo + Sail ² '+grade(scores[series]['rows'][key]['recheck'][i])+'</div>')
                page.append('</div>')
            page.append('</section>')
            if key in fixes:
                i=slots.index(fixes[key]['slot'])
                page.append('<aside>')
                for src,caption in [('turn','До'),('fix','После Klein')]:
                    sheet=Image.open(images/(edited+'_'+key)/src/'Sheet_00001_.png')
                    x,y=1024*(i%2),1024*(i//2)
                    pic=sheet.crop((x,y,x+1024,y+1024))
                    page.append('<div>'+img(pic,name+' · '+caption)+'<h4>'+caption+'</h4></div>')
                page.append('<div><h4>Проверка правки</h4><p>'+esc(notes[key])+'</p><details><summary>Промпт DeepSeek</summary>'+esc(fixes[key]['prompt'])+'</details></div></aside>')
            page.append('</article>')
    page.append('<footer>² После уточнений. Вся оценка относится к видимым признакам на рисунках. Сетки и посадка на персонаже не проверялись.</footer></main></body></html>')
    dest=current/'review.html'
    dest.write_text('\n'.join(page),encoding='utf-8')
    print(dest,dest.stat().st_size)

if __name__=='__main__': build()
