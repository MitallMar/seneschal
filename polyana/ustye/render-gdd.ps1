# Offline reader for GDD.md. Run from a trusted checkout in PowerShell 7.
[CmdletBinding()]
param([string]$OutFile, [switch]$Replace)
$ErrorActionPreference='Stop'
if (!$OutFile) {$OutFile=Join-Path $PWD.Path 'Геймдизайн.html'}
$target=[IO.Path]::GetFullPath($OutFile,$PWD.Path)
if ([IO.Path]::GetExtension($target) -ne '.html') {throw 'Expected an HTML output path'}
if (Test-Path -LiteralPath $target) {
    if (!$Replace -or !([IO.File]::ReadAllText($target).Contains('<title>Устье · Геймдизайн</title>'))) {throw 'Use a new path or -Replace for a previous export'}
}
$body=(ConvertFrom-Markdown -LiteralPath (Join-Path $PSScriptRoot 'GDD.md')).Html
$body=$body -replace 'href="([A-Z0-9-]+\.md)([^"]*)"','href="https://github.com/MitallMar/seneschal/blob/codex/anna-c1/polyana/ustye/$1$2"'
if ($body -notmatch 'id="g01-01"' -or $body -notmatch 'id="agenda"') {throw 'Expected decision links'}
$top=@'
<!doctype html>
<html lang="ru"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Устье · Геймдизайн</title>
<style>
*{box-sizing:border-box}
:root{--ink:#1a322f;--dim:#516461;--sea:#155f55;--line:#d6dbd0;--paper:#fbf9f2;--rust:#954433;--accent:#f1cf8b}
body{margin:0;color:var(--ink);background:var(--paper);font:17px/1.53 "Segoe UI",sans-serif}
#layout{display:grid;grid-template-columns:278px minmax(0,1fr);max-width:1600px;margin:auto}
aside{background:#122e2b;color:#fdfbf1}
nav{position:sticky;top:0;padding:31px 17px;max-height:100vh;overflow:auto;scrollbar-width:thin}
.brand{font:36px Georgia,serif;color:#f9e9c3;margin:0 10px 24px}.brand span{display:block;font:600 11px "Segoe UI",sans-serif;text-transform:uppercase;letter-spacing:.14em;color:#aed0c1;margin-top:8px}
nav a{display:flex;align-items:baseline;color:#e4ede6;padding:8px 10px;font-size:14px;line-height:1.28;text-decoration:none;gap:12px;border-radius:4px}
nav a:hover,nav a.active{background:#254b43;color:white}nav a.active{box-shadow:inset 3px 0 var(--accent)}
nav i{font:14px Georgia,serif;color:var(--accent);min-width:17px}nav hr{border:0;border-bottom:1px solid #48645b;margin:14px 9px}
main{padding:27px clamp(18px,4.6vw,82px) 100px;min-width:0}
header{display:flex;justify-content:space-between;align-items:center;color:var(--dim);font-size:13px;font-weight:600;letter-spacing:.09em;border-bottom:1px solid var(--line);padding-bottom:10px}
h1,h2,h3{line-height:1.16;font-family:Georgia,serif;font-weight:normal;text-wrap:balance;letter-spacing:-.02em}
h1{font-size:clamp(34px,3.8vw,60px);margin:26px 0 15px}h2{font-size:clamp(27px,2.4vw,36px);margin:38px 0 18px;border-top:1px solid var(--line);padding-top:27px}h3{font-size:25px}
p,li{max-width:84ch;overflow-wrap:anywhere}li{margin:12px 0}li::marker{font-weight:bold;color:var(--rust)}
a{color:var(--sea);text-underline-offset:3px;text-decoration-thickness:1px}a:hover{color:var(--rust)}
b,strong{font-weight:650}button,input,select{font:inherit;color:inherit;border:1px solid #b8c5ba;background:#fffefa;border-radius:6px;padding:8px 12px;min-width:0}button,select{cursor:pointer}button:focus-visible,input:focus-visible,a:focus-visible,select:focus-visible{outline:3px solid #c17f24;outline-offset:3px}button:hover{background:#e8f0e9}
#filter{display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:15px;background:#fbf9f2f7;position:sticky;top:0;padding:14px 0;border-bottom:1px solid var(--line);z-index:5}
#q{flex:1;min-width:145px}#found{font-weight:650;min-width:75px;text-align:right;font-size:14px}
#counts{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:22px 0 14px}
#counts button{display:flex;align-items:center;gap:14px;text-align:left;background:#e4ede4;color:#16524a;border:none;font-weight:600}
#counts button b{font:37px Georgia,serif}
#counts button:nth-child(2){background:#f0e9d8;color:#82531c}
#counts button:nth-child(3){background:#f6e5de;color:#8f412d}
#counts button:hover{box-shadow:inset 0 0 0 2px currentColor}
table{width:100%;border-spacing:0;border:1px solid var(--line);border-radius:8px;overflow:hidden;font-size:15.5px;line-height:1.5;margin:16px 0;background:#fffefa}
th{text-align:left;font-size:14px;background:#e6ede7}td,th{padding:13px 15px;vertical-align:top}td{border-top:1px solid var(--line);overflow-wrap:anywhere}td:first-child{font-weight:600}
tr:nth-child(even) td{background:#f7f6ef}tr.highlight td{background:#fff1cc!important}td a{display:inline-block}
tr.rule td:first-child{min-width:68px;white-space:nowrap}tr.rule td:nth-child(2){white-space:nowrap}tr.rule td:nth-child(3){width:63%;font-size:16px}tr.rule td:nth-child(4){font-size:14px}
.badge{font-size:13px;font-weight:650;display:inline-block;border-radius:5px;padding:3px 8px;line-height:1.5;background:#e4ede4;color:#16524a}.state1{background:#f0e9d8;color:#82531c}.state2{background:#f6e5de;color:#8f412d}
#empty{margin:28px 0;padding:28px;border:1px solid var(--line);text-align:center}
main tr, main h2 {scroll-margin-top:95px}
#topbtn{position:fixed;bottom:15px;right:13px;font-size:17px;border-radius:32px;text-decoration:none;background:#204f47;padding:8px 16px;color:#fff;z-index:4}
#sections{max-width:100%;display:none}
[hidden]{display:none!important}.subtle{font-size:14px;color:var(--dim)}
@media(max-width:1060px){#layout{display:block}aside{display:none}main{padding:17px 19px 70px}#sections{display:block;font-size:14px;max-width:60vw}header{font-size:11px}}
@media screen and (max-width:760px){#counts button{display:block;font-size:13px;text-align:center;padding:9px 3px}#counts button b{display:block;font-size:29px}body{font-size:16px}
#filter{font-size:14px;gap:5px}#found{font-size:13px;min-width:auto}button,select,input{padding:7px}main tr, main h2{scroll-margin-top:125px}
table,tbody,tr,td,tr.rule td:nth-child(3){display:block;width:100%;min-width:0;margin:0}table{border:none;background:none;overflow:visible}tr{margin:14px 0;border:1px solid var(--line);border-radius:7px;background:#fffefa;overflow:hidden}thead{position:absolute;height:1px;width:1px;overflow:hidden;clip-path:inset(100%)}
tr td,tr:nth-child(even) td{border:0;background:transparent;padding:9px 12px}
tr.rule td:nth-child(-n+2){display:inline-block;width:auto;padding-bottom:4px}
tr:not(.rule) td:first-child{background:#e8efe7}tr:not(.rule) td:not(:first-child)::before{content:attr(data-caption);display:block;font-size:12px;color:var(--dim);font-weight:bold}
tr.rule td:last-child{padding-top:0;font-size:14px}#q{flex-basis:100%}#sections{max-width:49vw}}
@media print{body{background:white;color:black;font-size:10pt}#layout{display:block}aside,header,#filter,#topbtn,#counts{display:none!important}main{padding:0}tr{break-inside:avoid}h2,h3{break-after:avoid}h1{font-size:21pt}h2{font-size:17pt}table,tr.rule td:nth-child(3),tr.rule td:last-child{font-size:9pt}td,th{padding:6px 5px}tr.rule td:nth-child(3){width:58%}a{text-decoration:none}table{overflow:visible}}
</style></head>
<body><div id="layout"><aside><nav><div class="brand">Устье<span>Доля искателя · 01</span></div></nav></aside>
<main><header><span>ГЕЙМДИЗАЙН · 20.12.2026</span><select id="sections" aria-label="Перейти к разделу"></select><button id="print" type="button">Печать</button></header>
<div id="filter"><input type="search" id="q" placeholder="Номер, тема или источник" aria-label="Найти пункт"><select id="state" aria-label="Статус"><option value="">Все статусы</option><option>Принято</option><option>Для пробы</option><option>Обсудить</option></select><button id="clear" type="button">Сбросить</button><span id="found" aria-live="polite"></span></div>
<div id="empty" hidden>По этому запросу нет пунктов. Попробуйте другое слово или сбросьте фильтр.</div>
<div id="doc">
'@
$end=@'
</div><a id="topbtn" href="#start">↑</a></main></div>
<script>
const $=q=>document.querySelector(q), all=q=>Array.from(document.querySelectorAll(q));
const doc=$('#doc'),nav=$('nav'),q=$('#q'),state=$('#state'),select=$('#sections');
const sources=['Принято','Для пробы','Обсудить'],sections=[],rows=[],intro=[],others=[];
let current=null;
for(const el of Array.from(doc.children)){
 const anchor=el.tagName==='P' && el.querySelector('a[id]');
 if(anchor&&anchor.id&&!anchor.textContent){
  current={key:anchor.id,items:[]};sections.push(current);el.remove();continue
 }
 if(!current){intro.push(el);continue}
 if(el.tagName==='H2'){
  current.title=el.textContent;el.id=current.key;current.head=el;
 }
 current.items.push(el);
}
const menu=[['start','Обзор'],...sections.map(g=>[g.key,g.title])];
for(const [id,title] of menu){
 const a=document.createElement('a');a.href='#'+id;
 let n=title.match(/^(\d\d) · (.*)/);
 if(id==='s01'||id==='conflicts')nav.append(document.createElement('hr'));
 if(n){const em=document.createElement('i');em.textContent=n[1];a.append(em,n[2])}else a.textContent=title;
 nav.append(a);select.add(new Option(title,id))
}
for(const table of all('table')){
 const labels=Array.from(table.tHead.rows[0].cells,th=>th.textContent);
 for(const tr of table.tBodies[0].rows){
  Array.from(tr.cells).forEach((td,i)=>td.dataset.caption=labels[i]);
  let target=tr.querySelector('a[id^=g]');if(!target)continue;
  tr.id=target.id;target.remove();tr.className='rule';
  const id=tr.cells[0].textContent.trim(),st=tr.cells[1].textContent.trim();
  const a=document.createElement('a');a.textContent=id;a.href='#'+tr.id;a.title='Ссылка на пункт '+id;tr.cells[0].replaceChildren(a);
  const badge=document.createElement('span');badge.className='badge state'+sources.indexOf(st);badge.textContent=st;tr.cells[1].replaceChildren(badge);
  const grp=sections.find(g=>g.key==='s'+id.slice(0,2));
  rows.push({row:tr,id,st,grp,txt:(tr.textContent+' '+grp.title).toLowerCase().replaceAll('ё','е')})
 }
}
for(const a of all('a[href^="https:"]')){a.target='_blank';a.rel='noopener noreferrer'}
const counts=document.createElement('div');counts.id='counts';intro[2].after(counts);intro.push(counts);
const statLine=intro.find(el=>el.textContent.includes('числу пунктов'));if(statLine)statLine.textContent=statLine.textContent.replace(/^.*?(?=Ещё )/,'');
for(let s of sources){
 let btn=document.createElement('button'),b=document.createElement('b');b.textContent=rows.filter(r=>r.st===s).length;
 btn.append(b,s);btn.onclick=()=>{state.value=s;q.value='';filter(true)};counts.append(btn);
}
const highlights=()=>all('tr.highlight').forEach(t=>t.classList.remove('highlight'));
function filter(scroll){
 const search=q.value.trim().toLowerCase().replaceAll('ё','е'), enabled=Boolean(search||state.value);let n=0;
 highlights();for(let x of intro)x.hidden=enabled;
 for(let r of rows){let visible=(!search||r.txt.includes(search))&&(!state.value||r.st===state.value);r.row.hidden=!visible;if(visible)n++}
 for(let g of sections){let visible=!enabled||rows.some(r=>r.grp===g&&!r.row.hidden);for(let x of g.items)x.hidden=!visible}
 $('#found').textContent=n+' из '+rows.length;$('#empty').hidden=!!n;
 if(scroll)window.scrollTo(0,0)
}
function jump(id){
 const groupOnly=/^s\d\d$/.test(id), place=document.getElementById(id);
 if(!groupOnly||!place||place.hidden){state.value='';q.value='';filter(false)}
 highlights();
 let parent=id.startsWith('g')?'s'+id.slice(1,3):id;
 select.value=parent;all('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+parent));
 if(id==='start'||!place)window.scrollTo(0,0);else{if(place.tagName==='TR')place.classList.add('highlight');place.scrollIntoView({block:'start'})}
}
document.addEventListener('click',e=>{const a=e.target.closest('a[href^="#"]');if(!a)return;e.preventDefault();history.replaceState(null,'',a.hash);jump(a.hash.slice(1))});
q.addEventListener('input',()=>filter(true));
state.onchange=()=>filter(true);$('#clear').onclick=()=>jump('start');select.onchange=()=>jump(select.value);
$('#print').onclick=()=>window.print();window.onhashchange=()=>jump(location.hash.slice(1));
filter(false);jump(location.hash.slice(1)||'start')
</script></body></html>
'@
[IO.File]::WriteAllText($target,$top+$body+$end,[Text.UTF8Encoding]::new($false))
Get-Item -LiteralPath $target | Select-Object FullName,Length
