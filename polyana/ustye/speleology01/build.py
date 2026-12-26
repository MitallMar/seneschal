"""Compile the field notes to one offline, printable HTML file. Python 3, stdlib."""
from pathlib import Path
import math, html, re, sys, base64
src = Path(__file__).resolve().parent
out = Path(sys.argv[1]) if len(sys.argv)>1 else Path('C:/Polyana/Dolya/research/Speleology01')
out.mkdir(parents=True,exist_ok=True)
names = dict(README='Выводы',FIELD='Полевой атлас',SHAPES='Процессы',MODELS='Симуляции',ART='Свет и цвет',TRIALS='Этюды')
urls=set()
esc=html.escape
def inline(line):
    def link(m):
        label,url=m.groups()
        if url.startswith('https://'):
            urls.add(url)
            return '<a target="_blank" rel="noopener noreferrer" href="'+esc(url)+'">'+esc(label)+'</a>'
        if url[:-3] in names:
            return '<a href="#'+url[:-3]+'">'+esc(label)+'</a>'
        assert url.startswith('../'),url
        return '<a href="https://github.com/MitallMar/seneschal/blob/codex/anna-c1/polyana/ustye/'+esc(url[3:])+'">'+esc(label)+'</a>'
    words=re.split(r'(\[[^]]+\]\([^)]+\))',line)
    s=''.join(link(re.fullmatch(r'\[([^]]+)\]\(([^)]+)\)',w)) if i%2 else esc(w) for i,w in enumerate(words))
    return re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',s)

def part(key):
    md=(src/(key+'.md')).read_text(encoding="utf-8-sig")
    assert '[[' not in md
    buf=['<article id="'+key+'">']
    mode=''
    for line in md.splitlines()+['']:
        typ='table' if line.startswith('|') else 'ul' if line.startswith('- ') else 'ol' if re.match(r'^\d+\. ',line) else ''
        start=typ!=mode
        if start:
            if mode:buf.append('</table></div>' if mode=='table' else '</'+mode+'>')
            if typ:buf.append('<div class="grid"><table>' if typ=='table' else '<'+typ+'>')
            mode=typ
        if not line:continue
        if typ=='table':
            if line.startswith('|---'):continue
            t='th' if start else 'td'
            buf.append('<tr>'+''.join('<'+t+'>'+inline(c.strip())+'</'+t+'>' for c in line.strip('|').split('|'))+'</tr>')
        elif typ:buf.append('<li>'+inline(line.split(' ',1)[1])+'</li>')
        elif line.startswith('!['):
            alt,f=re.fullmatch(r'!\[([^]]+)\]\(([^)]+)\)',line).groups()
            data=base64.b64encode((src/f).read_bytes()).decode()
            buf.append('<a class="drawing" href="data:image/svg+xml;base64,'+data+'" download="'+f+'"><img alt="'+esc(alt)+'" src="data:image/svg+xml;base64,'+data+'"></a>')
        elif line.startswith('#'):
            level=line.index(' ')
            h='h'+str(level)
            buf.append('<'+h+'>'+esc(line[level+1:])+'</'+h+'>')
            if line=='### Проверка масштаба':
                buf.append('''<aside><label>Перепад <output id="drop"></output><input type="range" min="50" max="500" step="5" value="500" id="h"></label>
<label>Угол <output id="angle"></output><input type="range" min="5" max="45" value="20" id="a"></label>
<div aria-live="polite" id="answer"></div><small>Постоянный уклон. Без ровных отрезков и обратных подъёмов.</small></aside>''')
        else:buf.append('<p>'+inline(line)+'</p>')
    return ''.join(buf)+'</article>'

chapters=''.join(part(k) for k in names)
nav=''.join('<a href="#'+k+'">'+str(i).zfill(2)+'　'+v+'</a>' for i,(k,v) in enumerate(names.items()))
page="""<!DOCTYPE html><html lang="ru"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Камень помнит воду · Доля искателя</title>
<style>
*{box-sizing:border-box}html{scroll-padding-top:18px}body{margin:0;color:#242c2c;background:#f6f3eb;font:17px/1.63 "Segoe UI",sans-serif}main{display:grid;grid-template-columns:235px minmax(0,860px);gap:54px;width:min(95%,1150px);margin:auto}nav{align-self:start;position:sticky;top:24px;padding-top:16px}
nav strong{font:normal 26px Georgia;color:#ad6036;display:block;margin-bottom:6px}nav small{display:block;color:#54625e;margin-bottom:26px;letter-spacing:1.6px;font-size:12px}
a{color:#176965;text-decoration-color:#91b5aa;text-underline-offset:3px}a:hover{color:#9e4f2e}
nav a{display:block;text-decoration:none;padding:10px 6px;border-bottom:1px solid #d5d6cc;font-size:16px}nav a.sel{background:#193840;color:#faf3df}
article{margin:32px 0 70px;overflow-wrap:anywhere}h1,h2{font-family:Georgia,serif;font-weight:400;line-height:1.18}
h1{font-size:clamp(34px,4.7vw,56px);letter-spacing:-.7px;border-top:4px solid #21444a;padding-top:22px;margin:0 0 14px}
h2{font-size:30px;color:#153f44;margin:44px 0 12px}h3{font-size:21px;color:#874629;margin:24px 0 9px}p,ul,ol{margin:10px 0 17px}li{margin:9px 0}article>h1+p{font:20px/1.45 Georgia;color:#795232}
.grid{max-width:100%;margin:16px 0 24px}table{width:100%;border-collapse:collapse;font-size:15px;line-height:1.49}
th,td{text-align:left;vertical-align:top;padding:11px 13px;border-bottom:1px solid #ccc9bd}th{background:#204147;color:#fff4d9;font-weight:500}td:first-child{width:22%;font-weight:600}tr:nth-child(odd){background:#efebe0}
img{display:block;width:100%;height:auto;margin:22px 0}aside{background:#142c32;color:#ebeadc;display:grid;grid-template-columns:1fr 1fr;gap:14px 28px;padding:24px;margin-top:20px}
aside div,aside small{grid-column:1/-1}aside div{font:23px Georgia;color:#f5d490}output{float:right}input{display:block;width:100%;accent-color:#e4b464}
@media(max-width:850px){html{scroll-padding-top:0}main{display:block;width:91%}nav{position:static}nav a{display:inline-block;font-size:14px}nav small{margin:0 0 8px}article{margin:20px 0 55px}table,tbody,td,tr{display:block}tr:first-child{display:none}td:first-child{width:100%;background:#204147;color:#fff4d9}td:first-child a{color:inherit}aside{grid-template-columns:1fr}}
@media print{body{background:white;font:11pt/1.4 Georgia}nav,aside{display:none}main{display:block;width:100%}article{break-before:page;margin:0}article:first-child{break-before:auto}h1{font-size:26pt}h2{font-size:17pt}h1,h2,h3{break-after:avoid}a{color:#204147}img,tr{break-inside:avoid}table{font-size:10pt}th{color:#173e45;background:#ddd}}
</style><main><nav><strong>Доля искателя</strong><small>СПЕЛЕОЛОГИЯ　/　01</small>"""+nav+"""</nav><div>"""+chapters+"""</div></main>
<script>
const byId=id=>document.getElementById(id);
function update(){
 const h=Number(byId('h').value), a=Number(byId('a').value), t=a*Math.PI/180;
 byId('drop').textContent=h+' м';byId('angle').textContent=a+'°';
 byId('answer').textContent='По склону '+Math.round(h/Math.sin(t)).toLocaleString('ru')+' м　·　В плане '+Math.round(h/Math.tan(t)).toLocaleString('ru')+' м';
}
document.querySelectorAll('input').forEach(i=>i.addEventListener('input',update));update();
function index(){const current=[...document.querySelectorAll('article')].filter(s=>s.getBoundingClientRect().top<120).pop()||byId('README');document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('sel',a.hash=='#'+current.id))}
window.addEventListener('scroll',index,{passive:true});index();
</script></html>"""
(out/'index.html').write_text(page,encoding='utf8')
print('chapters',len(names),'links',len(urls),'bytes',len(page.encode()))
