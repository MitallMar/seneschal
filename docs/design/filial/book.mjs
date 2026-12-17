// Сборка книги именно из шести документов этого предложения. Зависимостей нет.
// Поддержаны используемые здесь заголовки, ссылки, списки, цитаты, таблицы и образцы.
import {readFileSync as read, writeFileSync as write, accessSync} from 'node:fs'
import {join,resolve} from 'node:path'
import {fileURLToPath} from 'node:url'

const here=fileURLToPath(new URL('.',import.meta.url))
if(!process.argv[2])throw Error('node book.mjs <каталог с пятью эскизами и Устье.html>')
const folder=resolve(process.argv[2])
const game='Устье.html'
accessSync(join(folder,game))
const repo='https://github.com/MitallMar/seneschal/blob/codex/guild-concepts/docs/design/filial/'
const chapters=[
 ['README','intro','Замысел'],['sim','city','Город'],['people','men','Отряды'],
 ['research','sources','Находки'],['build','work','Разработка'],['art','art','Эскизы']
]
const drawings={
 '01-dvor.png':'Первый взгляд на гильдейский двор',
 '02-dvor.png':'Двор, куда вернутся искатели',
 '03-gorod.png':'Десятая осень. У старой дороги вырос город.',
 '04-stan.png':'Первая осень. У переправы ставят первые дома.',
 '05-lica.png':'Лица двора. Восьмерых различают даже в тесной строке книги.'
}
for(const name of Object.keys(drawings))accessSync(join(folder,name))
const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
function dest(s){
 if(s.startsWith('https://'))return s
 const part=chapters.find(([f])=>f+'.md'===s)
 if(part)return '#'+part[1]
 if(!/^[a-zA-Z0-9.]+$/.test(s))throw Error('Проверить ссылку '+s)
 return repo+s
}
function line(s){
 const re=/\x60([^\x60]+)\x60|\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)]+)\)/g
 let html='',pos=0
 for(const m of s.matchAll(re)){
  html+=esc(s.slice(pos,m.index))
  if(m[1])html+='<code>'+esc(m[1])+'</code>'
  else if(m[2])html+='<strong>'+esc(m[2])+'</strong>'
  else html+='<a href="'+esc(dest(m[4]))+'">'+esc(m[3])+'</a>'
  pos=m.index+m[0].length
 }
 return html+esc(s.slice(pos))
}
function drawing(src){
 const label=esc(drawings[src])
 return `<figure><a href="${src}"><img src="${src}" alt="${label}"></a><figcaption>${label}</figcaption></figure>`
}
const play=`<a class="play" href="${game}">Сыграть один приказ <span>↗</span></a>`
function chapter([file,id,title],k){
 const parts=read(join(here,file+'.md'),'utf8').trim().replaceAll('\r','').split(/\n\n+/)
 const links=[]
 const body=[]
 let n=0
 for(const block of parts){
  if(block.startsWith('[К замыслу]'))continue
  const lines=block.split('\n')
  const h=block.match(/^(#{1,3}) (.+)$/)
  if(h){
   const depth=h[1].length
   const caption=h[2]
   if(depth===1)continue
   const hash=id+'-'+(++n)
   if(depth===2){
    links.push(`<a href="#${hash}">${line(caption)}</a>`)
   }
   body.push(`<h${depth} id="${hash}">${line(caption)}</h${depth}>`)
   if(id==='art'&&drawings[caption])body.push(drawing(caption))
   if(caption==='Как посмотреть')body.push(play)
   if(caption==='Как растёт городок')body.push('<div class="wide pair">'+drawing('04-stan.png')+drawing('03-gorod.png')+'</div>')
   if(caption==='Что знать о человеке за десять секунд')body.push('<div class="wide">'+drawing('05-lica.png')+'</div>')
   if(caption==='Что строить на одного автора')body.push(drawing('02-dvor.png'))
  }else if(block.startsWith('\x60\x60\x60')){
   const code='<pre>'+esc(lines.slice(1,-1).join('\n'))+'</pre>'
   body.push(id==='art'?'<details><summary>Посмотреть задание ImageGen</summary>'+code+'</details>':code)
  }else if(block.startsWith('|')){
   const cells=s=>s.slice(1,-1).split('|').map(v=>v.trim())
   const count=cells(lines[0]).length
   if(!/^\|[-:| ]+\|$/.test(lines[1]))throw Error(lines[1])
   const row=(s,tag='td')=>{
    const v=cells(s)
    if(v.length!==count)throw Error(s)
    return '<tr>'+v.map(c=>'<' +tag+'>'+line(c)+'</'+tag+'>').join('')+'</tr>'
   }
   body.push(`<div class="wide matrix" tabindex="0" role="region" aria-label="Сравнение"><table style="min-width:${count*146}px"><thead>${row(lines[0],'th')}</thead><tbody>${lines.slice(2).map(s=>row(s)).join('')}</tbody></table></div>`)
  }else if(/^(-|\d+\.) /.test(block)){
   const tag=block.startsWith('-')?'ul':'ol'
   body.push('<'+tag+'>'+lines.map(s=>'<li>'+line(s.replace(/^(-|\d+\.) /,''))+'</li>').join('')+'</'+tag+'>')
  }else if(block.startsWith('> ')){
   body.push('<blockquote>'+line(block.slice(2))+'</blockquote>')
  }else body.push('<p>'+line(block)+'</p>')
 }
 const heading=parts[0].slice(2)
 return `<section id="${id}"><header><small>0${k+1} &nbsp; / &nbsp; ${title}</small>
 <h1>${id==='intro'?'Ради чего брать этот двор':esc(heading)}</h1></header>
 <div class="toc">${links.join('')}</div>
 ${body.join('\n')}
 <footer><a href="#top">↑ К началу</a> ${k<chapters.length-1?'<a href="#'+chapters[k+1][1]+'">Дальше · '+chapters[k+1][2]+' →</a>':play}</footer></section>`
}
const book=`<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Устье · Книга замысла</title>
<style>
*{box-sizing:border-box}html{--ink:#172e29;--spruce:#15332d;--paper:#f8f3e7;--rust:#8c4025;--gold:#e5b970;background:var(--paper);color:var(--ink);scroll-padding-top:72px}
body{margin:0;font:19px/1.61 Georgia,'Times New Roman',serif}
a{color:#8f4129;text-decoration-thickness:1px;text-underline-offset:3px}a:hover{color:#bd5d2f}
nav{display:flex;align-items:center;justify-content:center;gap:clamp(16px,2.4vw,36px);position:sticky;top:0;z-index:5;height:58px;background:var(--spruce);box-shadow:0 2px 6px #172e2930;overflow:auto;white-space:nowrap;padding:0 18px;font:600 14px 'Segoe UI',sans-serif}
nav a,.hero a{text-decoration:none;color:#f8f3e7}nav a:hover,nav a.active{color:var(--gold)}
nav .star{font:600 20px Georgia,serif;letter-spacing:3px;color:var(--gold)}
nav .start{color:var(--gold);border-left:1px solid #ffffff50;padding-left:22px}
.hero{background:#173830;position:relative;display:flex;min-height:clamp(410px,40vw,590px);align-items:end;overflow:hidden;color:var(--paper)}
.hero img{position:absolute;inset:0;height:100%;width:100%;object-fit:cover;object-position:50% 49%}
.hero:after{content:'';position:absolute;inset:0;background:linear-gradient(90deg,rgba(8,26,23,.9),rgba(8,26,23,.58) 26%,transparent 62%),linear-gradient(0deg,#10282260,transparent 58%)}
.hero div{margin:0 auto;width:min(1120px,88%);position:relative;z-index:2;padding:60px 0}
.hero h1{font-size:clamp(78px,9vw,132px);letter-spacing:-.043em;font-weight:normal;line-height:1;margin:7px 0 15px}
.hero p{font-size:clamp(20px,2vw,27px);line-height:1.28;margin:0 0 24px;max-width:435px;text-wrap:balance;text-shadow:0 1px 5px #172e29}
small{font:700 12px/1.5 'Segoe UI',sans-serif;letter-spacing:.18em;text-transform:uppercase;color:var(--rust)}
.hero small{color:#ffda99}
a.play{display:inline-flex;align-items:center;gap:19px;background:var(--gold);color:#152f29;padding:11px 20px;border-radius:4px;text-decoration:none;font:700 16px/1.4 'Segoe UI',sans-serif}
a.play:hover{background:#f9cf89;color:#102722}a.play span{font-size:20px}
section{margin:auto;width:min(826px,88%);padding:56px 0 0}
header h1{font-size:clamp(37px,4.2vw,61px);font-weight:normal;line-height:1.08;letter-spacing:-.032em;margin:12px 0 25px;text-wrap:balance}
.toc,footer{display:flex;flex-wrap:wrap;gap:9px 22px;font:600 14px/1.42 'Segoe UI',sans-serif}
.toc{padding:15px 0 18px;border-block:1px solid #bcae91;margin-bottom:32px}
.toc a,footer a{text-decoration:none}.toc a:hover,footer a:hover{text-decoration:underline}
h2,h3{line-height:1.2;text-wrap:balance}h2{font-size:clamp(29px,3vw,39px);font-weight:normal;margin:56px 0 20px;letter-spacing:-.015em}
h3{font-size:24px;color:var(--rust);margin:38px 0 14px}
p{margin:0 0 18px}li{margin:0 0 11px}li::marker{font-weight:bold;color:var(--rust)}ul,ol{padding-left:25px}p,li,td{overflow-wrap:anywhere}
blockquote{border-left:3px solid #bd8a45;font-size:1.18em;line-height:1.47;font-style:italic;margin:30px 0;padding:4px 0 5px 25px;color:#444532}
section>.play{margin:2px 0 22px}pre,code{font:15px/1.5 Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere}code{background:#ede5d3;padding:1px 3px}pre{padding:20px;background:#193630;color:#fff4d9;border-radius:5px}
.wide{--w:min(1100px,94vw);width:var(--w);margin:30px 0 30px calc((100% - var(--w))/2)}
.matrix{overflow:auto;border-bottom:1px solid #bcae91}
table{width:100%;border-collapse:collapse;font:16px/1.47 'Segoe UI',Arial,sans-serif}
th,td{text-align:left;vertical-align:top;padding:13px 15px;border-right:1px solid #91866626}
th{background:#204039;font-size:14px;color:#fff5e0}td:first-child{font-weight:600}tr:nth-child(odd) td{background:#eee7d6}
figure{margin:23px 0}figure img{display:block;width:100%;border-radius:4px}
figcaption{font:14px/1.5 'Segoe UI',sans-serif;color:#655741;padding-top:8px}
.pair{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}.pair figure{margin:0}
summary{cursor:pointer;color:var(--rust);font:600 16px 'Segoe UI',sans-serif}
footer{justify-content:space-between;align-items:center;border-top:1px solid #bcae91;margin:38px 0 10px;padding:22px 0 0}section:last-child{padding-bottom:60px}
@media(max-width:850px){nav{justify-content:flex-start}.hero div{padding:45px 0}.hero:after{background:linear-gradient(0deg,#081a17eb,transparent 110%),linear-gradient(90deg,#081a1740,transparent 80%)}.pair{grid-template-columns:1fr}section{padding-top:38px}body{font-size:18px}h3{font-size:22px}table{font-size:15px}th,td{padding:10px}}
@media print{nav,.toc,footer,.play,summary{display:none!important}.hero{min-height:260px;print-color-adjust:exact}body{font-size:11pt}section{width:100%;break-before:page}.wide{width:100%;margin:16px 0}.matrix{overflow:visible}table{min-width:0!important;font-size:9pt}th,td{padding:5px}th{color:#111}tr,figure{break-inside:avoid}h2,h3{break-after:avoid}}
</style></head>
<body id="top"><nav aria-label="Книга"><a class="star" href="#top">УСТЬЕ</a>
${chapters.map(([,id,title])=>'<a href="#'+id+'">'+title+'</a>').join('')}
<a class="start" href="${game}">К приказу ↗</a></nav>
<div class="hero"><img src="03-gorod.png" alt="Вид на долину и переправу к десятой осени"><div>
<small>Мир «Сенешаля» &nbsp; / &nbsp; 3256–3265</small><h1>Устье</h1>
<p>Вы отдали дом в залог за право открыть филиал. Через десять лет здесь будет город. Чей?</p>${play}</div></div>
<main>${chapters.map(chapter).join('\n')}</main>
<script>
const chapters=[...document.querySelectorAll('section')],links=[...document.querySelectorAll('nav a')].slice(1,-1)
function mark(){
 let n=-1
 chapters.forEach((s,i)=>{if(s.getBoundingClientRect().top<=120)n=i})
 links.forEach((a,i)=>a.classList.toggle('active',n===i))
}
window.addEventListener('scroll',mark,{passive:true})
mark()
</script></body></html>`
const path=join(folder,'Замысел.html')
write(path,book,'utf8')
console.log('Готово',path,Buffer.byteLength(book),'байт')
