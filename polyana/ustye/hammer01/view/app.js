import {Studio} from './studio.js';

const db=window.__hammers, items=db.items;
const find=slug=>items.find(x=>x.slug===slug);
const q=s=>document.querySelector(s), every=s=>[...document.querySelectorAll(s)];
const label=(s,t)=>{q(s).textContent=t};
const flag=(s,b)=>q(s).setAttribute('aria-pressed',String(b));
const fmt=x=>x.toLocaleString('ru-RU');
const group=(key,value)=>every('[data-'+key+']').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset[key]===value)));
const asset=state=>find(state.slug).models[state.stage==='raw'?'raw':state.finish+(state.stage==='far'?'_lod':'')];
const src=(slug,finish)=>'items/'+slug+'/'+finish+'.png';
const photo=(el,path)=>{if(el.getAttribute('src')!==path)el.src=path};
const tier=item=>String(({'1':'I','2':'II','3':'III'})[item.tier] || item.tier).replace(/^(ярус\s*)|(\s*ярус)$/gi,'');
const idOf=item=>/^\d+$/.test(item.di)?'DI-'+item.di.padStart(4,'0'):item.di;
const address=item=>[idOf(item),item.rev].filter(Boolean).join('@');
const repeated=item=>items.filter(t=>t.title===item.title).length>1;
function version(item) {
  if(!repeated(item))return '';
  if(item.slug==='svod2')return 'версия 2';
  if(item.slug==='svod')return 'версия 1';
  return item.rev;
}
const title=item=>item.title+(version(item)?' · '+version(item):'');
const material=finish=>finish==='steel'?'Железо':'Особое';
const stage=state=>state.stage==='raw'?'Sculta'+(state.spread?' · '+state.spread+'%':''):
  (state.stage==='far'?'Поход':'Blender')+' · '+material(state.finish);
const caption=state=>stage(state)+' · '+fmt(asset(state).tris)+' тр.';
const current={slug:db.default,stage:'near',finish:'steel',spread:0,part:-1};
let saved={...current,slug:current.slug==='svod2' && find('svod')?'svod':
  items.find(i=>i.slug!==current.slug)?.slug||current.slug};
if(saved.slug===current.slug)saved.stage='far';
let hand=false, comparing=false, holding=false, focus=false;
let flashTimer, epoch=0;
const modal=q('#modal');

function message(text,duration=2100) {
  clearTimeout(flashTimer);
  const flash=q('#flash');
  flash.hidden=!text;
  flash.textContent=text;
  if(text&&duration)flashTimer=setTimeout(()=>{flash.hidden=true},duration);
}
const studio=(()=>{
  try{return new Studio(q('#canvas'),db,asset)}
  catch(e){label('#busy','Для осмотра модели нужен WebGL 2');console.error(e);return null}
})();
if(studio)studio.onPart=index=>{
  current.part=index;
  q('#piece').value=String(index);
  range();
};
const labels={
  haft:'Древко',tenon:'Шип',key:'Клин',keycap:'Шляпка клина',grip:'Обмотка',seam:'Шов',
  ferrule:'Обойма',butt:'Навершие',end:'Нижний торец',gripstop:'Ограничитель',
  socket:'Втулка',neck:'Поясок',cheek:'Накладка',pin:'Штифт',lock:'Заклёпка',
  seal:'Оправа',table:'Плашка',mark:'Зарубка',body:'Головка',strike:'Боёк',
  poll:'Обух',cuff:'Обруч',lip:'Кант',stud:'Заклёпка',arch:'Арка',ridge:'Ребро',
  left:'Левый боёк',right:'Правый боёк',ring:'Кольцо',foot:'Опора',ear:'Штифт опоры',
  cap:'Боёк',hoop:'Обруч',collar:'Обойма',boss:'Заклёпка',face:'Боёк',back:'Обух',
  step:'Ступень',band:'Кант',jaw:'Зубец',mid:'Обойма',fork:'Заклёпка',surf:'Боёк',
  tail:'Пятка',crest:'Гребень',wave:'Заклёпка',block:'Головка'
};
function partName(name){
  const raw=name.split('_').at(-1);
  if(!raw)return name;
  const key=Object.keys(labels).sort((a,b)=>b.length-a.length).find(k=>raw.startsWith(k));
  if(!key)return name;
  const suffix=raw.slice(key.length);
  const detail=({up:'верхняя',down:'нижняя',left:'слева',right:'справа',front:'лицо',back:'оборот',
    high:'верх',low:'низ',a:'А',b:'Б',f:'лицо'})[suffix];
  const base=key==='step'&&name.startsWith('Bronze')?'Заклёпка':labels[key];
  return base+(detail?' · '+detail:'');
}

function rack(){
  for(const item of items){
    const b=document.createElement('button');
    b.className='pick';b.dataset.item=item.slug;b.title=address(item);
    const im=new Image();im.alt='';im.draggable=false;
    const text=document.createElement('div'), head=document.createElement('strong'), sub=document.createElement('small');
    head.textContent=item.title;
    sub.textContent=[tier(item)?tier(item)+' ярус':'',version(item)].filter(Boolean).join(' · ');
    text.append(head,sub);b.append(im,text);
    b.onclick=()=>choose(item.slug);
    q('#rack').append(b);
  }
}
function setFocus(show){
  focus=show;
  document.body.classList.toggle('focus',show);
  flag('#expandScene',show);
  q('#expandScene').title=show?'Вернуть панели · H':'Без панелей · H';
  studio?.requestDraw();
}
function choose(slug){
  if(current.slug===slug)return;
  current.slug=slug;
  current.part=-1;
  update();
  const b=q('#rack button[aria-pressed=true]');
  if(b)b.scrollIntoView({block:'nearest',inline:'nearest'});
}
function shift(delta) {
  const i=items.findIndex(i=>i.slug===current.slug);
  choose(items[(i+items.length+delta)%items.length].slug);
}
function parts() {
  const select=q('#piece');
  const names=asset(current).components;
  select.replaceChildren(new Option('Все детали · '+names.length,'-1'));
  names.forEach((name,id)=>{
    const option=new Option(partName(name)+' · '+name,String(id));
    option.title=name;
    select.add(option);
  });
  select.value=String(current.part);
  range(false);
}
function range(refresh=true) {
  q('#spread').value=current.spread;
  label('#rate',current.spread+'%');
  label('#factsB',caption(current));
  label('#explode',current.spread>0?'Собрать':'Разнести детали');
  if(refresh)studio?.setSpread(current.spread,current.part);
  const part=asset(current).components[current.part];
  const info=studio?.frames[1]?.pieces[current.part];
  q('#partLabel').hidden=!part||current.stage!=='raw';
  if(part)label('#partLabel',partName(part)+' · '+part);
  label('#pieceInfo',part?part+(info?' · '+fmt(info.count)+' тр.':''):'Можно выбрать на модели');
}
function info(){
  const item=find(current.slug), data=asset(current);
  const sample=find(saved.slug);
  const raw=current.stage==='raw';
  const noHand=!db.figures[current.stage==='far'?'far':'near']||
    ((comparing||holding)&&!db.figures[saved.stage==='far'?'far':'near']);
  if(noHand&&hand){hand=false;message('Для этого образца нет фигуры')}
  flag('#solo',!hand);flag('#held',hand);flag('#compare',comparing);
  q('#held').disabled=!!noHand;
  group('stage',current.stage);group('finish',current.finish);group('item',current.slug);
  for (const b of every('[data-item]'))photo(b.querySelector('img'),src(b.dataset.item,current.finish));
  for (const b of every('[data-finish]'))photo(b.querySelector('img'),src(item.slug,b.dataset.finish));
  label('#counter',String(items.indexOf(item)+1).padStart(2,'0')+' / '+String(items.length).padStart(2,'0'));
  label('#kind',tier(item)?'Ярус '+tier(item)+' · E31':'E31');
  label('#title',item.title);
  const link=q('#identifier');
  label('#identifier span',address(item)||'E31');
  if(/^DI-\d+@[A-Za-z0-9._-]+$/.test(address(item))){
    link.href='../../Library/index.html#'+address(item);
    link.title='Открыть карточку в библиотеке · '+address(item);
  }else{
    link.removeAttribute('href');
    link.title='';
  }
  label('#note',item.note);q('#note').hidden=!item.note;
  label('#length',(Math.round(1000*(data.max[1]-data.min[1]))/10).toLocaleString('ru-RU')+' см');
  label('#triangles',fmt(data.tris));
  q('#triangles').title='Только оружие';
  label('#compact',title(item)+' · '+caption(current));
  q('#finish').hidden=raw;
  q('#parts').hidden=!raw;
  q('#partLabel').hidden=true;
  if(raw)parts();
  label('#nameA',title(sample));label('#nameB',title(item));
  label('#factsA',caption(saved));label('#factsB',caption(current));
  label('#sampleName',title(sample));label('#sampleFacts',stage(saved));
  photo(q('#openSample img'),src(sample.slug,saved.finish));
  q('#openSample').title='Сравнить с образцом · '+address(sample);
  q('#comparison').hidden=!comparing;
  document.body.classList.toggle('comparing',comparing);
  if(studio){
    flag('#side',!studio.wipe);flag('#wipe',studio.wipe);
    flag('#light',!!studio.warm);flag('#wire',!!studio.wire);
  }
  document.title=title(item)+' · Доля искателя';
}
async function update(){
  const ticket=++epoch;
  info();
  if(!studio)return;
  studio.comparing=comparing;
  studio.sampleOnly=holding;
  const ok=await studio.replace((comparing||holding)?{...saved}:null,{...current},hand);
  if(ticket!==epoch||!ok)return;
  if(current.stage==='raw'){
    const slot=studio.frames[1];
    if(slot.pieces.length===q('#piece').options.length-1){
      slot.pieces.forEach((p,i)=>{
        const opt=q('#piece').options[i+1];
        opt.textContent=partName(p.name)+' · '+p.name;
        opt.title=p.name+' · '+fmt(p.count)+' тр.';
      });
    }
    range();
  }
}
function remember(){
  saved={...current};
  message('Запомнили · '+title(find(current.slug))+' · '+stage(current),1200);
  update();
}
function compare(on) {
  holding=false;
  comparing=on;
  update();
}
function setMode(wipe) {
  if(!studio)return;
  studio.wipe=wipe;
  flag('#side',!wipe);flag('#wipe',wipe);
  studio.requestDraw();
}
function hold(on) {
  if(holding===on)return;
  holding=on;
  if(on)message('А · '+title(find(saved.slug))+' · '+stage(saved),0);
  else message('');
  update();
}
function showGuide(){
  label('#modalTitle','Управление');
  q('#image').hidden=true;q('#guide').hidden=false;
  modal.showModal();
}
function showIcon(){
  const item=find(current.slug);
  label('#modalTitle',title(item)+' · '+material(current.finish));
  q('#image').hidden=false;q('#guide').hidden=true;
  photo(q('#image'),src(item.slug,current.finish));modal.showModal();
}
q('#closeDialog').onclick=()=>modal.close();
modal.onclick=e=>{if(e.target===modal||e.target===q('#image'))modal.close()};
q('#photo').onclick=showIcon;
q('#showHelp').onclick=showGuide;
q('#solo').onclick=()=>{hand=false;update()};
q('#held').onclick=()=>{hand=true;update()};
q('#remember').onclick=remember;
q('#compare').onclick=()=>compare(!comparing);
q('#openSample').onclick=()=>compare(!comparing);
q('#side').onclick=()=>setMode(false);
q('#wipe').onclick=()=>setMode(true);
q('#swap').onclick=()=>{
  const old={...current};
  Object.assign(current,saved);
  saved=old;
  update();
  q('#rack button[aria-pressed=true]')?.scrollIntoView({block:'nearest',inline:'nearest'});
};
q('#expandScene').onclick=()=>setFocus(!focus);
q('#reset').onclick=()=>studio?.preset('hero');
q('#wire').onclick=()=>{
  if(!studio)return;
  studio.wire=!studio.wire;flag('#wire',studio.wire);studio.decorate();
};
q('#light').onclick=()=>{
  if(!studio)return;
  studio.warm=!studio.warm;flag('#light',studio.warm);studio.decorate();
};
q('#closer').onclick=()=>studio?.magnify(1.28);
q('#farther').onclick=()=>studio?.magnify(1/1.28);
q('#explode').onclick=()=>{current.spread=current.spread?0:100;range()};
q('#spread').oninput=e=>{current.spread=Number(e.target.value);range()};
q('#piece').onchange=e=>{current.part=Number(e.target.value);range()};
for(const b of every('[data-stage]'))b.onclick=()=>{
  current.stage=b.dataset.stage;
  current.part=-1;update();
};
for(const b of every('[data-finish]'))b.onclick=()=>{current.finish=b.dataset.finish;update()};
for(const b of every('[data-preset]'))b.onclick=()=>studio?.preset(b.dataset.preset);
let keyboardNav=false;
window.addEventListener('pointerdown',()=>{keyboardNav=false});
window.addEventListener('keydown',e=>{
  if(e.code==='Tab'&&e.shiftKey)keyboardNav=true;
  if(e.code==='Tab'&&keyboardNav)return;
  if(modal.open||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return;
  if(['SELECT','INPUT'].includes(e.target.tagName)&&!['Escape','KeyM','Tab','KeyV'].includes(e.code))return;
  if(e.code==='Escape'){
    if(focus)setFocus(false);
    else if(comparing)compare(false);
    else studio?.preset('hero');
  }else if(e.code==='Tab') {
    e.preventDefault();
    if(!e.repeat)compare(!comparing);
  }else if(e.code==='Space') {
    e.preventDefault();
    if(!e.repeat)hold(true);
  }else if(e.code==='KeyM'&&!e.repeat)remember();
  else if(e.code==='KeyH'&&!e.repeat)setFocus(!focus);
  else if(e.code==='KeyV'&&comparing&&!e.repeat)setMode(!studio?.wipe);
  else if(e.code==='KeyW'&&!e.repeat)q('#wire').click();
  else if(e.code==='KeyL'&&!e.repeat)q('#light').click();
  else if(e.code==='KeyR')studio?.preset('hero');
  else if(/^Digit[1-5]$/.test(e.code))every('[data-preset]')[Number(e.code.at(-1))-1].click();
  else if(e.code==='ArrowLeft'||e.code==='ArrowRight'){
    e.preventDefault();
    shift(e.code==='ArrowLeft'?-1:1);
  }
});
window.addEventListener('keyup',e=>{if(e.code==='Space')hold(false)});
window.addEventListener('blur',()=>hold(false));
rack();update();
