const DB=JSON.parse(document.getElementById('data').textContent);
const {cards,sheets,figures,chapters:sec}=DB;
const ids=Object.fromEntries(cards.map(c=>[c.id,c]));
const bySlug=(a,slug)=>a.find(q=>q.slug===slug)||a[0];
const $=q=>document.querySelector(q);
const tabs={figure:'На фигуре',sheet:'Фотолисты',catalog:'Каталог',compare:'Сравнение',ledger:'Ведомость'};
const e=v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
const norm=v=>String(v||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim().replace(/\s+/g,' ');
const uniq=a=>Array.from(new Set(a));
const action=(a,t,cls='btn',value='',props='')=>'<button class="'+cls+'" data-act="'+a+'" data-value="'+e(value)+'" '+props+'>'+t+'</button>';
const link=(url,title)=>'<a target="_blank" rel="noopener noreferrer" href="'+e(url)+'">'+e(title)+' ↗</a>';
const count=(n,a,b,c)=>n+' '+(n%10===1&&n%100!==11?a:n%10>=2&&n%10<=4&&!(n%100>=12&&n%100<=14)?b:c);
const allTypes=Object.values(sec.groups).flat();
const uses=uniq(cards.flatMap(c=>c.use.map(u=>u.replace('?','')))).sort((a,b)=>a.localeCompare(b,'ru'));
const words=Object.fromEntries(cards.map(c=>[c.id,norm([c.id,c.type,c.title,c.aliases,c.place_date,c.evidence,c.form,c.context,c.fit,c.adapt,...c.codes,...c.use,...c.region.map(i=>sec.areas[i]),c.source.name,c.source.inventory||'',sec.museums[c.source.museum]].join(' '))]));
const main=$('#main'), dlg=$('#modal');
let state={},last=null,limit=30,photoIndex=0,credits=false,compareView={},basket=[],noteTimer=0;
try{basket=uniq(JSON.parse(localStorage.getItem('arm-picks')||'[]').filter(i=>ids[i])).slice(0,6)}catch{}
const clean=x=>Object.fromEntries(Object.entries(x).filter(([k,v])=>v!==''&&v!==false&&v!=null));
const href=(changes,base={})=>'#'+new URLSearchParams(clean({...base,...changes})).toString();
const parse=()=>Object.fromEntries(new URLSearchParams(location.hash.slice(1)));
const jump=(changes,base=state,replace=false)=>{
 let h=href(changes,base);
 if(replace){history.replaceState(history.state,'',h);state=parse()}
 else if(location.hash!==h)location.hash=h;
 else render();
};
function note(text){
 let el=$('#toast');el.textContent=text;el.hidden=false;clearTimeout(noteTimer);noteTimer=setTimeout(()=>el.hidden=true,2300);
}
function picker(name,entries,selected,empty){
 return '<select aria-label="'+e(empty)+'" data-filter="'+name+'"><option value="">'+e(empty)+'</option>'+entries.map(([a,b])=>'<option value="'+e(a)+'" '+(a===selected?'selected':'')+'>'+e(b)+'</option>').join('')+'</select>';
}
const opts=xs=>xs.map(t=>[t,t]);
function controls(name,items,val){
 return '<span class="toggle">'+items.map(([i,title])=>action('switch',e(title),String(val)===String(i)?'on':'',i,'data-key="'+name+'" aria-pressed="'+(String(val)===String(i))+'"')).join('')+'</span>';
}
function check(k,t,v){return '<label><input type="checkbox" data-switch="'+k+'" '+(v?'checked':'')+'>'+e(t)+'</label>'}
function navbar(){
 $('#nav').innerHTML=Object.entries(tabs).map(([v,n])=>{
 let url=v==='compare'?{view:v,ids:basket.join(',')}:{view:v};
 if(v==='figure'||v==='sheet')url.sheet=(v==='figure'?figures:sheets).some(x=>x.slug===state.sheet)?state.sheet:'axe';
 return '<a '+(v===state.view?'aria-current="page" ':'')+'href="'+href(url)+'">'+n+(v==='compare'&&basket.length?'<sup>'+basket.length+'</sup>':'')+'</a>'
 }).join('');
}
function aside(page,groups,mode){
 let isList=mode==='catalog', list='',mobile=[];
 const to=val=>{
  if(isList)return href({type:val,group:'',code:'',card:''},state);
  const props={view:mode,sheet:val};
  for(let k of ['mono','large','blind'])props[k]=state[k];
  return href(props);
 };
 for(let [name,items] of groups){
  list+='<div class="caption">'+e(name)+'</div>';
  for(const [id,title] of items){
   const u=to(id);mobile.push([u,title]);
   list+='<a href="'+u+'" '+(id===page?'aria-current="page"':'')+'>'+e(title)+'</a>'
  }
 }
 return '<aside><div class="list"><div class="scroll">'+list+'</div></div><select class="mobile" data-route aria-label="Выбор темы">'+mobile.map(([u,t])=>'<option value="'+u+'" '+(u===to(page)?'selected':'')+'>'+e(t)+'</option>').join('')+'</select></aside>';
}
function layout(side,body){return '<div class="layout">'+side+'<div>'+body+'</div></div>'}
function pin(id,icon=false){
 const yes=basket.includes(id), title=yes?'Убрать из сравнения':'Добавить в сравнение';
 const text=icon?(yes?'✓':'+'):(yes?'✓ В сравнении':'＋ Сравнить');
 return action('pin',text,(icon?'pin':'btn')+(yes?' on':''),id,'title="'+title+'" aria-label="'+title+' · '+e(ids[id].title)+'" aria-pressed="'+yes+'"');
}
function hold(){
 return basket.length?'<div class="hold"><a href="'+href({view:'compare',ids:basket.join(',')})+'">Сравнение · '+basket.length+' →</a>'+action('clear','Очистить','')+'</div>':'';
}
const total=c=>c.source.photos?.length||1;
const imageUrl=(p)=>DB.local?'media/'+encodeURIComponent(p.file):p.url;
function frame(c,v=0,mode='open',num=false){
 let pic=c.source.photos?.[v], n=total(c),locked=mode==='modal'||mode==='compare';
 let img=pic?'<img loading="'+(locked?'eager':'lazy')+'" src="'+e(imageUrl(pic))+'" alt="'+e(c.title)+(v?', вид '+(v+1):'')+'">':sketch(c.diagram)+'<span class="kind">схема</span>';
 if(pic&&num&&n>1)img+='<span class="kind counter">'+n+' '+(n<5?'вида':'видов')+'</span>';
 if(!locked)img+=action('open','','image',c.id,'data-img="'+v+'" aria-label="Открыть · '+e(c.title)+'"');
 if(n>1&&mode!=='open')img+=action('photo','‹','round prev',-1,'aria-label="Предыдущий вид"')+action('photo','›','round next',1,'aria-label="Следующий вид"');
 return '<div class="frame" data-frame="'+mode+'" data-id="'+c.id+'" data-at="'+v+'">'+img+'</div>';
}
const home=(view,slug)=>'<a class="txt" href="'+href({view,sheet:slug})+'">'+(view==='sheet'?'Рассмотреть весь лист':'Сравнить на фигуре')+' →</a>';
function selected(s,i){
 const item=s.items[i],c=ids[item.id];
 return frame(c,item.view,'focus')+'<section class="focuscopy"><div class="over">'+(c.diagram?'Условная схема':'Музейный пример')+'</div><h2>'+e(c.title)+'</h2><p class="mini">'+e(c.place_date)+'</p><p>'+e(item.detail)+'</p><div class="acts">'+action('open','О вещи','btn solid',c.id,'data-img="'+item.view+'"')+pin(c.id)+'</div>'+home('sheet',s.slug)+'</section>';
}
function overview(){
 let out='<div class="wallbar wrapbar"><div><div class="over">Доля искателя · Атлас снаряжения</div><h1>Силуэты на одной фигуре</h1></div><div class="acts">'+check('mono','Только контур',state.mono)+check('blind','Без подписей',state.blind)+'<a href="#view=figure" class="txt">К отдельным листам →</a></div></div>';
 out+='<p class="mini wallinfo">Высота человека без шлема 100 px · варианты для эскиза, не реконструкции. Выбери силуэт, чтобы открыть соответствующий пример.</p>';
 return '<div class="wall">'+out+figures.map(s=>
 '<section class="band"><div><a href="'+href({view:'figure',sheet:s.slug})+'"><h3>'+e(s.title)+'</h3></a><p class="mini">'+e(s.lesson)+'</p></div><div class="figstrip '+(state.mono?'mono ':'')+(state.blind?'hidewords':'')+'">'+
 s.items.map(i=>'<a class="pawn" href="'+href({view:'figure',sheet:s.slug,pick:i.kind})+'" aria-label="'+e(i.name)+'">'+figure(s.slug,i.kind)+'<span>'+e(i.name)+'</span></a>').join('')+'</div></section>').join('')+'</div>'
}
function figurePage(){
 if(state.wall)return overview();
 const s=bySlug(figures,state.sheet), index=Math.max(0,s.items.findIndex(i=>i.kind===state.pick));
 const side=aside(s.slug,[['Сравнить форму',figures.map(x=>[x.slug,x.title])]],'figure');
 let c='<div class="over">Одна фигура · разное снаряжение</div><h1>'+e(s.headline)+'</h1><p class="intro">'+e(s.lesson)+'</p>';
 c+='<div class="controls">'+controls('large',[['','100 px'],['1','150 px']],state.large||'')+check('mono','Только контур',state.mono)+check('blind','Без подписей',state.blind)+'<a href="#view=figure&wall=1" class="txt">Все силуэты →</a></div>';
 c+='<div class="figstrip '+(state.mono?'mono ':'')+(state.large?'large ':'')+(state.blind?'hidewords blind':'')+'">'+s.items.map((item,k)=>action('pick',figure(s.slug,item.kind)+'<span>'+e(item.name)+'</span>','pawn',item.kind,'aria-label="'+e(item.name)+'" aria-pressed="'+(index===k)+'"')).join('')+'</div>';
 c+='<div class="legend mini"><span>'+(state.mono?'Контур целиком':'<i></i> Выделены различия')+' · высота человека без головного убора '+(state.large?'150':'100')+' px</span><span>Схемы для эскиза · пропорции условны</span></div>';
 c+='<div id="focus" class="focus" '+(state.blind?'style="display:none"':'')+'>'+selected(s,index)+'</div>';
 if(state.blind)c+='<div class="callout">Сравни фигуры по контуру. '+action('reveal','Показать подписи','txt')+'</div>';
 c+=pager(s,figures,'figure');
 return layout(side,c+hold());
}
function pager(s,arr,mode){
 const n=arr.indexOf(s),a=arr[(n+arr.length-1)%arr.length],b=arr[(n+1)%arr.length];
 function url(o){return href({view:mode,sheet:o.slug,mono:state.mono,large:state.large,blind:state.blind})}
 return '<div class="footbar"><a href="'+url(a)+'">← '+e(a.title)+'</a><a href="'+url(b)+'">'+e(b.title)+' →</a></div>';
}
function tile(c,title,text,v=0,compact=false){
 const current=c.evidence;
 const flag=['предмет','находка'].includes(current)?'':' · '+current;
 return '<section class="item">'+frame(c,v,'open',compact)+pin(c.id,true)+'<h3>'+action('open',e(title),'',c.id,'data-img="'+v+'"')+'</h3><p>'+e(text)+'</p>'+(compact?'':'<p class="mini" style="margin-top:7px">'+e(c.place_date+flag)+'</p>')+'</section>';
}
function sheetPage(){
 const s=bySlug(sheets,state.sheet);
 const groups=uniq(sheets.map(s=>s.group)).map(g=>[g,sheets.filter(x=>x.group===g).map(x=>[x.slug,x.title])]);
 const side=aside(s.slug,groups,'sheet');
 const target=s.query[0]==='@'?{group:s.query.slice(1)}:s.query[0]==='!'?{use:s.query.slice(1)}:{type:s.query};
 const alt=s.items.some(i=>i.other!=null);
 let p='<div class="over">'+e(s.group)+' · '+e(s.title)+'</div><h1>'+e(s.headline)+'</h1><p class="intro">'+e(s.lesson)+'</p>';
 p+='<div class="controls">'+(alt?controls('side',[['','Основной вид'],['1','Другой ракурс']],state.side||''):'')+check('blind','Без подписей',state.blind)+(figures.some(d=>d.slug===s.slug)?home('figure',s.slug):'')+'</div>';
 p+='<div class="cards '+(state.blind?'hidewords':'')+'" style="margin-top:0">'+s.items.map(o=>tile(ids[o.id],o.name,o.text,state.side?(o.other??o.view):o.view)).join('')+'</div>';
 if(!state.blind)p+='<div class="callout"><div class="over">Для эскиза</div><p>'+e(s.test)+'</p></div>';
 p+='<div class="wrapbar" style="margin:15px 0">'+action('six','Сравнить весь лист','btn',s.slug)+'<a class="txt" href="'+href({view:'catalog',...target})+'">Больше примеров в каталоге →</a></div>'+pager(s,sheets,'sheet');
 return layout(side,p+hold());
}
function queryMatch(c,a){
 if(a.type&&c.type!==a.type)return false;
 if(a.group&&!sec.groups[a.group]?.includes(c.type))return false;
 if(a.code&&!c.codes.includes(a.code))return false;
 if(a.slot&&!DB.slots[a.slot]?.includes(c.id))return false;
 if(a.era&&!c.era.includes(a.era))return false;
 if(a.region&&!c.region.includes(a.region))return false;
 if(a.use&&!c.use.some(t=>t.replace('?','')===a.use))return false;
 if(a.photos&&!c.source.photos)return false;
 if(a.level&&c.level!==a.level)return false;
 return norm(a.q).split(' ').every(w=>/^(?:eq|an|e|p|q|l)\d\d$/.test(w)?c.codes.includes(w.toUpperCase()):words[c.id].includes(w));
}
const resetLink='<a class="txt" href="#view=catalog">Сбросить всё</a>';
function resultHtml(){
 let all=cards.filter(c=>queryMatch(c,state));
 return '<div class="wrapbar"><p class="mini" id="matches" aria-live="polite">'+count(all.length,'предмет или свидетельство','примера','примеров')+'</p>'+resetLink+'</div>'+
 (all.length?'<div class="cards catalog">'+all.slice(0,limit).map(c=>tile(c,c.title,c.place_date+(c.evidence==='предмет'?'':' · '+c.evidence),0,true)).join('')+'</div>':'<div class="empty"><h2>Нет совпадений</h2>Попробуй убрать один фильтр или оставь в поиске часть слова.</div>')+
 (all.length>limit?'<div class="acts" style="margin-top:25px">'+action('more','Показать ещё '+Math.min(30,all.length-limit),'btn solid')+action('all','Показать все','btn')+'</div>':'');
}
function catalog(){
 const groups=[['Весь каталог',[['','Все формы']]],...Object.entries(sec.groups).map(([g,types])=>[g,types.map(i=>[i,i])])];
 let side=aside(state.type||'',groups,'catalog');
 let title=state.type||state.group||'Каталог снаряжения';
 let item=state.code?DB.mapping.find(x=>x.code===state.code):null;
 if(item)title=item.name;
 let f='<div class="row"><h1>'+e(title)+'</h1>'+action('random','Случайный пример','btn')+'</div>';
 if(item)f+='<p class="intro">'+e(item.code+' · '+item.note)+'</p>';
 f+='<div class="filters"><input aria-label="Поиск по каталогу" type="search" value="'+e(state.q)+'" id="query" placeholder="Например, бород, дхал, E05">'+
 picker('era',Object.entries(sec.eras).sort(([a],[b])=>(+a||10)-(+b||10)),state.era,'Все эпохи')+
 picker('region',Object.entries(sec.areas),state.region,'Все регионы')+picker('use',opts(uses),state.use,'Все назначения')+'</div>';
 f+='<div class="morefilter">'+picker('slot',opts(Object.keys(DB.slots)),state.slot,'Все ячейки')+
 picker('level',[['A','Есть прямое описание'],['B','Есть оговорка'],['C','Спорная роль']],state.level,'Все оценки источников')+
 '<div class="controls" style="padding:0;margin:0">'+check('photos','Только с фото в атласе',state.photos)+'</div></div>';
 f+='<div class="rule"></div><div id="results">'+resultHtml()+'</div>';
 return layout(side,f+hold());
}

function cardsInfo(c){
 const items=[['Что видно',c.form],['Назначение и оговорки',c.context],['На фигуре · эскиз',c.fit],['Что можно изменить',c.adapt]];
 return '<div class="info">'+items.map(([a,b])=>'<h4>'+a+'</h4><p>'+e(b)+'</p>').join('')+'</div>';
}
function refs(c,v){
 const s=c.source, license=sec.license[s.museum],views=s.photos?.[v]?.url||s.view;
 const rel=(c.related||[]).map(id=>action('open',e(ids[id].title),'txt',id));
 const codes=c.codes.map(code=>'<a class="chip" href="'+href({view:'catalog',code})+'">'+code+'</a>');
 return '<details class="ref" '+(credits?'open':'')+'><summary>Источник и масштаб</summary>'+
 '<p><b>'+e(sec.museums[s.museum])+'</b><br>'+e(s.name)+(s.inventory?'<br>№ '+e(s.inventory):'<br>Отдельный номер в использованной записи не указан')+'</p>'+
 '<p>'+e(s.detail||'')+'</p><p>'+e(c.size||'Сопоставимая мерка не приведена')+'</p>'+
 '<p>'+e(c.evidence)+' · '+e(sec.levels[c.level])+'</p>'+
 '<div class="links">'+link(s.url,'Первоисточник')+(views?link(views,'Изображение источника'):'')+
 (s.api?link(s.api,'Данные музея'):'')+(c.references||[]).map(j=>link(j.url,j.title)).join('')+'</div>'+
 (s.photos?'<p class="small">'+link(license[1],license[0])+'<br>'+e(s.credit)+'</p>':'<p class="small">Схема автора атласа. Права на изображения в источнике принадлежат их владельцам.</p>')+
 (rel.length?'<h4>Сопоставить</h4><div class="acts">'+rel.join('')+'</div>':'')+
 (codes.length?'<p>Для поиска по ведомости</p><div class="acts">'+codes.join('')+'</div>':'')+'</details>';
}
function slider(c){
 let s=c.source,thumb=s.photos||[];
 return frame(c,photoIndex,'modal')+(thumb.length>1?'<div class="thumbs">'+thumb.map((img,i)=>action('thumb','<img alt="Вид '+(i+1)+'" src="'+e(imageUrl(img))+'">',i===photoIndex?'on':'',i)).join('')+'</div>':'')+
 '<p class="mini">'+(c.diagram?'Условная схема по описанию, без масштаба. '+link(s.view||s.url,'Посмотреть источник'):e(sec.museums[s.museum])+' · '+link(thumb[photoIndex].url,'Фото музея'))+'</p>';
}
const xbtn=action('close','×','round','','aria-label="Закрыть"');
function modal(c){
 photoIndex=Number(state.pic)||0;
 if(photoIndex<0||photoIndex>=total(c)||!Number.isInteger(photoIndex))photoIndex=0;
 let r='<div class="row dtop"><span class="over">'+e(c.type)+' · '+e(c.evidence)+'</span><div class="acts">'+
 action('url','Ссылка','txt')+xbtn+'</div></div>';
 r+='<div class="inner"><div class="pictures">'+slider(c)+'</div><div class="dtext"><h2>'+e(c.title)+'</h2>'+
 '<p class="mini">'+e(c.place_date)+'</p>'+cardsInfo(c)+'<div class="acts">'+pin(c.id)+
 '<a class="btn" href="'+href({view:'catalog',type:c.type})+'">Все · '+e(c.type.toLowerCase())+'</a></div>';
 if(c.level==='C')r+='<p class="mini">Роль или обстоятельства использования остаются открытыми.</p>';
 r+=refs(c,photoIndex)+'</div></div>';
 dlg.innerHTML=r;
 if(!dlg.open)dlg.showModal();
 dlg.scrollTop=0;
}
function compare(){
 const set=basket.map(i=>ids[i]);
 const q=set.length>3?3:Math.max(1,set.length);
 let p='<div class="wrapbar"><h1>Сравнение</h1><div class="acts"><a class="btn" href="#view=catalog">＋ В каталог</a>';
 if(set.length)p+=action('clear','Очистить','btn')+action('url','Ссылка','btn')+action('export','Сохранить выборку','btn solid');
 p+='</div></div>';
 if(!set.length)return p+'<div class="empty"><h2>Выбери вещи для сравнения</h2><p>Нажми «＋» на снимках или возьми целый лист. Сравнить можно до шести вещей.</p><div class="acts">'+
 ['axe','shields','cross','set'].map(slug=>action('six',e(bySlug(sheets,slug).title),'btn',slug)).join('')+'</div></div>';
 p+='<div class="controls">'+controls('compareText',[['','Силуэт и назначение'],['1','Все пояснения']],state.compareText||'')+
 '<span class="mini">Фотографии и схемы в разном масштабе</span></div>';
 return p+'<div class="compare" style="--cols:'+q+'">'+set.map(c=>{
  const v=compareView[c.id]||0;
  return '<div class="item"><div class="row"><button class="txt" data-act="open" data-value="'+c.id+'">О вещи ↗</button>'+
   action('pin','Убрать','txt',c.id)+'</div>'+frame(c,v,'compare')+
   '<h3>'+e(c.title)+'</h3><div class="mini">'+e(c.place_date)+'</div><div class="summary">'+
   (state.compareText?cardsInfo(c):'<div class="info"><p>'+e(c.form)+'</p><p>'+e(c.context)+'</p></div>')+
   '</div></div>'}).join('')+'</div>';
}
function ledger(){
 const q=norm(state.q),group=state.section;
 const arr=DB.mapping.filter(r=>(!group||r.group===group)&&norm([r.group,r.code,r.name,r.state,...r.ids].join(' ')).includes(q));
 return '<div class="wrapbar"><h1>Ведомость и пробелы</h1><a class="btn" href="#view=catalog">В каталог →</a></div><p class="intro">'+e(DB.slotInfo)+'</p>'+
 '<div class="filters"><input type="search" aria-label="Найти код" id="query" placeholder="Код или название" value="'+e(state.q)+'">'+
 picker('section',opts(uniq(DB.mapping.map(r=>r.group))),group,'Все группы')+
 '<a class="txt" href="#view=ledger">Сбросить</a></div><p class="mini">Старые коды дают направления поиска. Ссылок может быть несколько, это не число самостоятельных конструкций. Бёдра доступны в каталоге по ячейке.</p>'+
 '<table><thead><tr><th>Код</th><th>Вещь</th><th class="mapcol">Связь</th><th>Граница</th></tr></thead><tbody>'+
 arr.map(r=>'<tr><td>'+e(r.code)+'</td><td>'+(r.ids.length?'<a class="txt" href="'+href({view:'catalog',code:r.code})+'">'+e(r.name)+' ('+r.ids.length+') ↗</a>':e(r.name))+'</td><td class="mapcol">'+e(r.state)+'</td><td>'+e(r.note)+'</td></tr>').join('')+'</tbody></table>'+
 (!arr.length?'<p class="callout">Совпадений нет.</p>':'');
}
function about(){
 dlg.innerHTML='<div class="dtop row"><div class="over">Доля искателя · '+DB.rev+'</div>'+xbtn+'</div><article class="guide">'+
 '<h2>Сначала силуэт</h2><p>Сравни две вещи на фигуре. Если при высоте 100 пикселей остаётся одна и та же форма, подумай, нужна ли вторая модель. Фотолисты помогают понять, откуда взялись пропорции, а что можно сочинить заново.</p>'+
 '<p>Здесь '+figures.length+' сравнений на фигуре, '+sheets.length+' тематических листов и '+cards.length+' карточек. Схемы и маленькие фигуры нарисованы специально для сравнения. Они не воспроизводят музейные пропорции точно. Высота относится к фигуре без шлема в пикселях CSS. На экране с масштабированием число физических точек отличается.</p>'+
 '<h3>Как смотреть</h3><p>Нажми на силуэт, чтобы сменить пример. На фотолистах переключай ракурс сразу у нескольких вещей. В карточке клавиши ← и → меняют снимок, Esc закрывает её. «＋» добавляет предмет к сравнению. На странице сравнения можно сохранить выбранные карточки в JSON. Атлас хранит выбор в этом браузере, если он разрешает локальное хранение.</p>'+
 '<h3>Как искать</h3><p>Введи часть слова, например «плет», местное название или код. Пробел объединяет условия. Регион может относиться к изготовлению, месту находки или культурной атрибуции. Конкретную связь поясняет карточка. Эпоха показывает пересечение с датировкой, включая компоненты разных лет. Для отдельных недатированных вещей указан контекст сбора. «Без даты» выделено отдельно.</p>'+
 '<h3>Что подтверждено</h3><p>Названия и датировки следуют использованным источникам. Назначение может относиться к типу или к отдельной вещи. Внутри вкладки «Источник и масштаб» есть ссылка, номер при наличии, ограничение и иногда дополнительная публикация. Мерка относится к указанному предмету, части или серии и не задаёт игровой размер. Степень уверенности относится к назначению и контексту, не к каждой догадке об устройстве.</p>'+
 '<p>«На фигуре» и «Что можно изменить» в карточках — предложения для художника. Не проверялись механика, столкновения, эффективность, историческая частота, баланс или совместимость с конкретной моделью. Гравировка, цвет и материал могут быть авторскими. Парадность описывает назначение, трофейность — путь предмета.</p>'+
 '<h3>Пределы обзора</h3><p>От раннего железного века до конца XIX века. Региональные границы условны. Сохранность металла и доступность музейных снимков сильно смещают выборку. Особенно много европейских лат и японских вещей, хуже представлены мягкая защита, обычные сумки и древки из органики. Число примеров не показывает популярность оружия.</p>'+
 '<p>Крупные изображения на карточках предоставили '+link(sec.license.met[1],'The Met')+' и '+link(sec.license.cma[1],'Кливлендский музей искусств')+' по CC0. Для других собраний оставлены ссылки и условные схемы. Снимки музейных предметов и схемы приведены в разном масштабе. Сайты некоторых музеев проверяют браузер. '+(DB.local?'Изображения для этого издания хранятся рядом со страницей.':'Снимки этого издания загружаются из музейных каталогов.')+'</p>'+
 '<p>Эта подборка не изменяет игру, список вещей и число ячеек.</p></article>';
 dlg.showModal();dlg.scrollTop=0;
}
function render(){
 const old=state;
 state=parse();
 if(!Object.hasOwn(tabs,state.view))state.view='figure';
 if(state.view==='compare'&&state.ids!=null){basket=uniq(state.ids.split(',').filter(id=>Object.hasOwn(ids,id))).slice(0,6);save()}
 const route=href({card:'',pic:''},state);
 const changed=last!==route;
 if(changed){
  let menuTop=(!last||old.view!==state.view)?0:$('.scroll')?.scrollTop||0;
  const keepY=old.view===state.view&&old.sheet===state.sheet&&old.wall===state.wall&&old.type===state.type&&last!=null;
  if(old.view!==state.view||(!state.card&&!old.card&&state.view==='catalog'))limit=30;
  if(dlg.open)dlg.close();
  navbar();
  main.innerHTML=({figure:figurePage,sheet:sheetPage,catalog,compare,ledger})[state.view]();
  if($('.scroll')){
   const s=$('.scroll'),active=s.querySelector('[aria-current]');
   s.scrollTop=menuTop;
   if(active&&(active.offsetTop<s.scrollTop||active.offsetTop+active.offsetHeight>s.scrollTop+s.clientHeight))s.scrollTop=active.offsetTop-70;
  }
  if(!keepY)window.scrollTo(0,0);
  last=route;
 }
 let c=Object.hasOwn(ids,state.card)?ids[state.card]:null;
 if(c){modal(c);document.title=c.title+' · Атлас';}
 else{if(dlg.open)dlg.close();document.title=(state.view==='figure'?bySlug(figures,state.sheet).title:state.view==='sheet'?bySlug(sheets,state.sheet).title:tabs[state.view])+' · Атлас снаряжения';}
}
function save(){
 try{localStorage.setItem('arm-picks',JSON.stringify(basket))}catch{}
}
function replace(changes){
 jump(changes,state,true);if(!state.view)state.view='figure';
 last=href({card:'',pic:''},state);
}
function closeDlg(){
 if(!state.card){dlg.close();return}
 credits=false;
 if(history.state?.atlasOverlay){history.back()}
 else {replace({card:'',pic:''});render()}
}
function changePhoto(frame,v){
 const c=ids[frame.dataset.id],n=total(c),i=(n+v)%n,mode=frame.dataset.frame;
 if(mode==='modal'){
  photoIndex=i;replace({pic:i||''});
  const t=dlg.querySelector('.thumbs')?.scrollLeft||0;
  $('.pictures').innerHTML=slider(c);
  if($('.thumbs')){
   $('.thumbs').scrollLeft=t;
   const el=$('.thumbs .on');
   if(el)el.scrollIntoView({block:'nearest',inline:'nearest'});
  }
  let expanded=$('.ref').open;
  $('.ref').outerHTML=refs(c,i);$('.ref').open=expanded;
 } else {
  if(mode==='compare')compareView[c.id]=i;
  if(mode==='focus')$('.focuscopy [data-act="open"]').dataset.img=i;
  frame.outerHTML=windowFrame(c,i,mode);
 }
}
const windowFrame=frame;
function repin(){
 navbar();
 document.querySelectorAll('[data-act=pin]').forEach(el=>{
  const id=el.dataset.value;
  if(el.closest('.compare'))return;
  el.outerHTML=pin(id,el.classList.contains('pin'));
 });
 $('.hold')?.remove();
 if(state.view==='compare'){
  replace({ids:basket.join(',')});main.innerHTML=compare();
 }else if(basket.length)main.insertAdjacentHTML('beforeend',hold());
}
function exportCards(){
 let obj={revision:DB.rev,labels:sec,cards:basket.map(id=>ids[id])};
 const a=document.createElement('a'),u=URL.createObjectURL(new Blob([JSON.stringify(obj,null,2)],{type:'application/json;charset=utf-8'}));
 a.href=u;a.download='ArmsAtlas-selection.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),4000);
}

function openCard(id,i=0){
 credits=false;
 let dest=href({card:id,pic:i||''},state);
 if(state.card)history.replaceState(history.state,'',dest);
 else history.pushState({atlasOverlay:true},'',dest);
 render()
}
document.addEventListener('click',ev=>{
 const btn=ev.target.closest('[data-act]');
 if(!btn)return;
 const v=btn.dataset.value,act=btn.dataset.act;
 if(act==='pin'){
  if(basket.includes(v))basket=basket.filter(i=>i!==v);
  else if(basket.length<6)basket.push(v);
  else{if(dlg.open)btn.textContent='Уже шесть вещей';else note('В сравнении уже шесть вещей. Сначала убери одну.');return}
  save();repin();
 }
 if(act==='clear'){basket=[];save();repin()}
 if(act==='pick'){
  replace({pick:v});
  const s=bySlug(figures,state.sheet),i=s.items.findIndex(t=>t.kind===v);
  document.querySelectorAll('.pawn').forEach(el=>el.setAttribute('aria-pressed',el===btn?'true':'false'));
  $('#focus').innerHTML=selected(s,i);
 }
 if(act==='reveal'||act==='switch'){
  const changes=act==='reveal'?{blind:''}:{[btn.dataset.key]:v};
  jump(changes);
 }
 if(act==='open')openCard(v,btn.dataset.img==null?(compareView[v]||0):+btn.dataset.img);
 if(act==='random'){
  const items=cards.filter(c=>queryMatch(c,state));
  if(items.length)openCard(items[Math.floor(Math.random()*items.length)].id);
  else note('В этой выборке нет вещей')
 }
 if(act==='close')closeDlg();
 if(act==='about')about();
 if(act==='photo'){let f=btn.closest('.frame');changePhoto(f,+f.dataset.at+Number(v))}
 if(act==='thumb')changePhoto($('.pictures .frame'),Number(v));
 if(act==='more'||act==='all'){
  const y=window.scrollY;
  limit=act==='more'?limit+30:cards.length;
  $('#results').innerHTML=resultHtml();
  window.scrollTo(0,y);
 }
 if(act==='six'){
  const s=bySlug(sheets,v);basket=s.items.map(x=>x.id);
  compareView=Object.fromEntries(s.items.map(x=>[x.id,x.view]));save();
  jump({view:'compare',ids:basket.join(',')},{});
 }
 if(act==='export')exportCards();
 if(act==='url'){
  if(state.view==='compare'&&!state.card)replace({ids:basket.join(',')});
  if(navigator.clipboard)navigator.clipboard.writeText(location.href).then(()=>{btn.textContent='Скопировано';setTimeout(()=>btn.textContent='Ссылка',1800)},()=>window.prompt('Локальный адрес', location.href));
  else window.prompt('Локальный адрес',location.href);
 }
});
document.addEventListener('change',ev=>{
 const el=ev.target,d=el.dataset;
 if(d.route!=null)location.hash=el.value;
 if(d.filter)jump({[d.filter]:el.value});
 if(d.switch)jump({[d.switch]:el.checked?'1':''});
});
document.addEventListener('input',ev=>{
 if(ev.target.id!=='query')return;
 let q=ev.target.value;replace({q});
 document.querySelectorAll('aside a,aside option').forEach(el=>{const attr=el.tagName==='A'?'href':'value',u=el.getAttribute(attr);if(u?.startsWith('#'))el.setAttribute(attr,href({q},Object.fromEntries(new URLSearchParams(u.slice(1))))) });
 if(state.view==='catalog'){limit=30;$('#results').innerHTML=resultHtml()}
 if(state.view==='ledger'){
  const temp=document.createElement('div');temp.innerHTML=ledger();
  $('table').innerHTML=temp.querySelector('table').innerHTML;
  $('main .callout')?.remove();
  if(temp.querySelector('.callout'))main.append(temp.querySelector('.callout'))
 }
});
document.addEventListener('keydown',ev=>{
 if(ev.target.matches('input,select,textarea'))return;
 if(dlg.open&&state.card&&['ArrowLeft','ArrowRight'].includes(ev.key)){
  ev.preventDefault();changePhoto($('.pictures .frame'),photoIndex+(ev.key==='ArrowRight'?1:-1));
 }
 if(!dlg.open&&ev.key==='/'){
  ev.preventDefault();
  if(state.view!=='catalog'){location.hash='view=catalog';setTimeout(()=>$('#query')?.focus(),70)}
  else $('#query').focus();
 }
});
document.addEventListener('error',ev=>{
 const im=ev.target;if(!im.matches?.('.frame img'))return;
 const f=im.closest('.frame'),c=ids[f.dataset.id];
 im.hidden=true;f.insertAdjacentHTML('beforeend','<span class="mini" style="z-index:1">'+link(c.source.url,'Открыть в каталоге музея')+'</span>');
},true);
dlg.addEventListener('cancel',ev=>{ev.preventDefault();closeDlg()});
dlg.addEventListener('click',ev=>{if(ev.target===dlg){const r=dlg.getBoundingClientRect();if(ev.clientX<r.left||ev.clientX>r.right||ev.clientY<r.top||ev.clientY>r.bottom)closeDlg()}});
window.addEventListener('hashchange',render);
window.addEventListener('popstate',()=>{if(location.hash!==href({},state))render()});
render();
