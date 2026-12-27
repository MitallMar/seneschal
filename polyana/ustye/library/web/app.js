'use strict';
const data=JSON.parse(document.getElementById('records').textContent);
const $=id=>document.getElementById(id);
const mk=(tag,cls='',text='')=>{const x=document.createElement(tag);if(cls)x.className=cls;if(text!=='')x.textContent=text;return x};
const put=(parent,...kids)=>{parent.append(...kids);return parent};
const btn=(text,handler,cls='outline')=>{const x=mk('button',cls,text);x.type='button';x.onclick=handler;return x};
const option=(select,text,value)=>select.add(new Option(text,value));
const num=n=>(+n).toLocaleString('ru-RU');
const norm=s=>String(s).normalize('NFC').toLowerCase().replaceAll('ё','е');
const bytes=n=>n>=1048576?(n/1048576).toFixed(1).replace('.',',')+' МиБ':num(Math.ceil(n/1024))+' КиБ';
const plural=(n,one,two,many)=>n%100>=11&&n%100<=14?many:n%10===1?one:n%10>=2&&n%10<=4?two:many;
const titles={run:'Бег',walk:'Шаг',trot:'Рысь',bite:'Укус с места',alert:'Настороженность',start:'Разгон',stop:'Торможение',strike:'Бросок',prepare:'Подготовка',miss:'Промах',interrupt:'Прерывание',fall:'Падение',hit:'Реакция на удар',sweep:'Взмах',brake:'Торможение',sidestep:'Боковой шаг',snatch:'Захват',ambush:'Засада',duck:'Пригнуться',crawl:'Ползком',open:'Раскрытие',perch:'Насест',launch:'Старт',slap:'Шлепок',turn:'Поворот',wait:'Ожидание',brace:'Упор',charge:'Разгон',ram:'Таран',cover:'Налёт',loop:'Петля',snap:'Хлопок',left90:'Поворот налево 90°',right90:'Поворот направо 90°',left180:'Поворот налево 180°',right180:'Поворот направо 180°',walkIn:'Начало шага',walkOut:'Конец шага',trotIn:'Начало рыси',trotOut:'Конец рыси',walkTrot:'Шаг → рысь',trotWalk:'Рысь → шаг',trotRun:'Рысь → бег',runTrot:'Бег → рысь'};
for(const [side,direction] of [['Left','влево'],['Right','вправо']]){
  for(const angle of [90,180,360])titles['leap'+side+angle]='Прыжок '+direction+' '+angle+'°';
  titles['step'+side+'45']='Шаг '+direction+' 45°';
}
const ru=k=>titles[k]||titles[k.split('_').at(-1).toLowerCase()]||k;
const uri=path=>new URL(data.art+path.split('/').map(encodeURIComponent).join('/'),location.href).href;
const win=path=>{const p=decodeURIComponent(new URL(uri(path)).pathname);return /^\/[a-z]:\//i.test(p)?p.slice(1).replaceAll('/','\\'):p};
function link(txt,path,cls=''){let a=mk('a',cls,txt);a.href=uri(path);a.target='_blank';a.rel='noopener';return a}
function note(txt){return mk('p','muted',txt)}
let screen='catalog',chosen='',current='',timeout;
const cards=new Map(),references=new Map(),grouped=new Map(),index=[];
for(const c of data.cards){
  cards.set(c.id,c);
  for(const v of c.versions){
    const ref=c.id+'@'+v.rev,primary=v.files.find(f=>f.slot===v.primary),model=primary.model;
    const clips=Object.keys(model?.clips||{}),rig=model?.rigs.length===1?model.rigs[0]:null;
    const obj={c,v,ref,primary,model,clips,rig,active:v.rev===c.current,approval:c.preliminary===v.rev?'Предварительно одобрено':''};
    obj.search=norm([c.title,c.kind,data.kinds[c.kind],c.family,c.id,ref,...c.aliases,...c.tags,v.origin,v.note,data.states[v.state],obj.approval,v.rev,
      ...v.files.flatMap(f=>[f.label,f.slot,f.path,f.sha256,ref+'/'+f.slot]),...clips.flatMap(k=>[k,ru(k),ref+'#'+k,model.clips[k].digest])].join(' '));
    index.push(obj);references.set(ref,obj);
    if(obj.active)references.set(c.id,obj);
    for(const f of v.files){
      if(!grouped.has(f.sha256))grouped.set(f.sha256,new Map());
      const files=grouped.get(f.sha256);
      if(!files.has(f.path))files.set(f.path,[]);
      files.get(f.path).push(obj);
    }
  }
}
const duplicates=[...grouped].filter(([,p])=>p.size>1).sort((a,b)=>b[1].size-a[1].size);
const stats=data.stats;
const active=index.filter(x=>x.active);
const root=$('detail');
const panel=$('content');
function notify(msg){
  const n=$('toast');
  (root.open?root:document.body).append(n);
  n.textContent=msg;n.hidden=false;clearTimeout(timeout);timeout=setTimeout(()=>n.hidden=true,2100)
}
async function clip(text){
  try{await navigator.clipboard.writeText(text);notify('Скопировано')}
  catch{
    const x=mk('textarea');x.style.position='fixed';x.style.opacity=0;
    (root.open?root:document.body).append(x);x.value=text;x.select();
    const ok=document.execCommand('copy');x.remove();
    if(ok)notify('Скопировано');else window.prompt('Скопируйте значение',text)
  }
}
function picture(r,badges=true){
  const wrap=mk('div','picture'),img=mk('img');
  const f=r.v.files.find(f=>f.slot===r.v.poster);
  const thumb=data.previews[r.primary.sha256];
  if(thumb||f){
    img.loading=badges?'lazy':'eager';
    img.alt=r.c.title;
    if(thumb)img.src='previews/'+thumb;
    else{
      img.src=uri(f.path);
      img.className=(f.role==='reference'&&f.path.startsWith('ShiftI26'))?'ref':'opaque';
    }
    img.onerror=()=>{img.remove();wrap.append(mk('span','small','Изображение недоступно'))}
    wrap.append(img)
  }else wrap.append(mk('span','big',r.primary.path.split('.').at(-1).toUpperCase()))
  if(badges){
    const t=r.model?(r.rig?r.rig.bones+' '+plural(r.rig.bones,'кость','кости','костей'):'GLB'):r.c.kind==='material'?'КАРТЫ':'РИСУНОК';
    wrap.append(mk('span','tag'+(!r.model?' sketch':''),t));
    if(!r.active)wrap.append(mk('span','tag history','История'))
  }
  return wrap
}
function showRef(r,k=''){
  const dest=r.ref+(k?'#'+encodeURIComponent(k):'');
  if(location.hash.slice(1)===dest)inspect(r,k);else location.hash=dest
}
function card(r){
  const x=btn('',()=>showRef(r),'card');x.dataset.id=r.ref;
  const d=mk('div','desc');
  d.append(mk('span','id',r.c.id+'  ·  '+r.v.rev),mk('h3','',r.c.title),mk('span','small',r.c.family));
  const anim=r.clips.length;
  const caption=r.model?num(r.model.triangles)+' тр.':r.c.kind==='material'?'Комплект 1K':'Иллюстрация';
  const badge=anim?anim+' '+plural(anim,'клип','клипа','клипов'):r.model?.morphs?r.model.morphs+' формы':data.states[r.v.state];
  d.append(put(mk('div','line'),mk('span','',caption),mk('span',anim?'anim':'',badge)));
  if(r.approval)d.append(mk('div','anim',r.approval));
  x.append(picture(r),d);return x
}
function moveRow(r,list){
  const x=mk('div','rowbox'),content=mk('div'),tags=mk('div','tags');
  const thumb=btn('',()=>showRef(r),'');thumb.setAttribute('aria-label',r.c.title);thumb.append(picture(r,false));
  content.append(btn(r.c.title,()=>showRef(r),'big'),mk('span','id',r.ref),note(r.c.family+' · '+data.states[r.v.state]));
  for(const k of list){
    const chip=btn(ru(k),()=>showRef(r,k),'chip');
    chip.title=k+' · '+num(r.model.clips[k].seconds)+' с';tags.append(chip)
  }
  content.append(tags);x.append(thumb,content);return x
}
function dupRow(sha,paths){
  const box=mk('details','block');
  const first=[...paths.values()][0][0],summary=mk('summary');
  summary.append(mk('strong','',first.c.title+'  ·  '+[...paths.keys()][0].split('/').at(-1)),mk('span','muted','  /  '+paths.size+' '+plural(paths.size,'путь','пути','путей')));
  box.append(summary,note('SHA-256 · '+sha));
  const list=mk('ul');
  for(const [path,refs] of paths){
    const li=mk('li');li.append(link(path,path),' ');
    for(const r of refs)li.append(btn(r.ref,()=>showRef(r),'short'));
    list.append(li)
  }
  box.append(list);return box
}
function detailsPart(title){
  const x=mk('section','part');
  x.append(mk('h4','',title));return x
}
function summaryFacts(r){
  const facts=r.model?[[num(r.model.triangles),'треугольники'],[r.rig?num(r.rig.bones):r.model.rigs.length?'несколько':'—','кости'],[r.clips.length||'—','клипы'],[bytes(r.primary.bytes),'основной GLB']]:[[bytes(r.primary.bytes),'основной файл'],[r.v.files.length,'всего файлов']];
  const box=mk('div','statbox');
  for(const [value,title] of facts)box.append(put(mk('div','stat',value),mk('small','',title)));
  return box
}
function openDialog(){
  if(!root.open)root.showModal();
  root.scrollTop=0;panel.replaceChildren();$('return').textContent='← К списку';$('return').onclick=dismiss
}
function inspect(r,key=''){
  openDialog();current=r.ref;
  const frame=mk('div'),main=mk('section','inspector'),info=mk('div'),bar=mk('div','version');
  const selector=mk('select');selector.setAttribute('aria-label','Версия');
  for(const v of [...r.c.versions].reverse())option(selector,v.rev+(v.rev===r.c.current?' · основная':''),v.rev);
  selector.value=r.v.rev;selector.onchange=()=>showRef(references.get(r.c.id+'@'+selector.value));selector.disabled=r.c.versions.length<2;
  bar.append(btn(r.c.id,()=>clip(r.ref),'id'),selector);
  info.append(bar,mk('h3','',r.c.title),mk('div','anim',r.c.family+'  /  '+data.states[r.v.state]),summaryFacts(r));
  if(r.approval){
    info.append(mk('p','anim',r.approval+' · До общего просмотра моделей'));
    const history=mk('details','block');
    history.append(mk('summary','','Заметка при регистрации'),mk('p','',r.v.note));
    info.append(history);
  }else info.append(mk('p','',r.v.note));
  const actions=mk('div','action');
  actions.append(btn('Скопировать путь',()=>clip(win(r.primary.path)),'gold'),btn('Сравнить',()=>pair(r)));
  if(r.c.aliases.length)info.append(note('Коды  ·  '+r.c.aliases.join('  ·  ')));
  info.append(actions);
  const slide=mk('div'),thumbs=mk('div','previewbar');
  const pics=r.v.files.filter(f=>['image','reference','movie'].includes(f.role));
  const switcher=(label,fn)=>{
    const b=btn(label,()=>{
      for(const t of thumbs.children)t.classList.toggle('picked',t===b);
      const media=fn();
      slide.replaceChildren(media);
      if(media instanceof HTMLVideoElement){
        media.scrollIntoView({block:'nearest'});
        media.play().catch(()=>{if(media.isConnected)notify('Включите воспроизведение в плеере')});
      }
    });
    thumbs.append(b);return b
  };
  if(data.previews[r.primary.sha256])switcher('Модель',()=>picture(r,false));
  for(const f of pics){
    switcher(f.label,()=>{
      if(f.role==='movie'){const vid=mk('video','previewVideo');vid.src=uri(f.path);vid.controls=true;vid.muted=true;vid.playsInline=true;return vid}
      const im=mk('img',f.role==='image'?'opaque':'ref');
      im.src=uri(f.path);im.alt=f.label;return put(link('',f.path,'picture'),im)
    })
  }
  if(thumbs.children.length){
    const button=[...thumbs.children].find(x=>x.textContent===r.v.files.find(f=>f.slot===r.v.poster)?.label);
    (data.previews[r.primary.sha256]?thumbs.firstChild:button||thumbs.firstChild).click()
  }else slide.append(picture(r,false));
  frame.append(slide,thumbs,note(r.v.origin+' · '+data.rights[r.v.rights]));
  if(!r.active)frame.append(note('Открыта предыдущая версия. Основная — '+r.c.current+'.'));
  if(r.model?.extensions.length)frame.append(note('Требуются расширения GLB  ·  '+r.model.extensions.join(', ')));
  if(r.model?.morphs)frame.append(note('Ключей формы  ·  '+r.model.morphs));
  main.append(frame,info);panel.append(main);
  if(r.clips.length){
    const moves=detailsPart('Движения'),keys=mk('div','tags'),detail=mk('div');
    let defaultButton;
    for(const k of r.clips){
      const b=btn(ru(k),()=>{
        for(const t of keys.children)t.setAttribute('aria-pressed',String(t===b));
        const meta=r.model.clips[k],ref=r.ref+'#'+k;
        const path=data.movement[r.ref]?.[k];
        detail.replaceChildren(note(ref+'   ·   '+num(meta.seconds)+' с   ·   '+num(meta.tracks)+' дорожек   ·   '+num(meta.keys)+' ключей'),
          ...(path?[put(mk('p','muted'),document.createTextNode(
             (path.loop?'За цикл':'За клип')+'   ·   '+num(path.metres)+' м   ·   '+num(path.mean_mps)+' м/с в среднем   ·   поворот '+num(path.turn_deg)+'°'+
             (path.events.length?'   ·   '+path.events.map(([name,t])=>name+' '+num(t)+' с').join('   /   '):'')))]:[]),
          btn('Копировать ID движения',()=>clip(ref),'short'),' ',btn('Копировать хеш каналов',()=>clip(meta.digest),'short'));
      },'chip');b.title=k;keys.append(b);if(k===key)defaultButton=b
    }
    (defaultButton||keys.firstChild).click();moves.append(keys,detail);panel.append(moves)
  }
  const peers=active.filter(x=>x.c.id!==r.c.id&&x.rig?.unique&&r.rig?.unique&&x.rig.layout===r.rig.layout);
  if(peers.length||r.c.links.length){
    const part=detailsPart('Связанные работы');
    for(const x of peers){
      const title=x.rig.bind===r.rig.bind?'Совпадает привязка':'Нужна подгонка';
      part.append(btn(x.c.title+'  ·  '+title,()=>pair(r,x),'outline'),' ')
    }
    for(const x of r.c.links){
      const other=references.get(x.to);
      part.append(put(mk('p'),btn(other.c.title,()=>showRef(other),'short'),mk('span','muted','   '+x.note)))
    }
    panel.append(part)
  }
  const files=detailsPart('Файлы  ·  '+r.v.files.length);
  for(const f of r.v.files){
    const row=mk('div','file'),left=mk('div'),right=mk('div','actions');
    left.append(link(f.label,f.path),mk('span','muted',bytes(f.bytes)+(f.model?' · '+num(f.model.triangles)+' тр.':'')),mk('code','',f.path));
    const hash=mk('details'),count=grouped.get(f.sha256).size;
    hash.append(mk('summary','mono','SHA-256   '+f.sha256.slice(0,12)+'…'+(count>1?'   ·   '+count+' '+plural(count,'путь','пути','путей'):'')),mk('code','',f.sha256));
    if(count>1)for(const p of grouped.get(f.sha256).keys())if(p!==f.path)hash.append(mk('code','',p));
    left.append(hash);
    right.append(btn('Путь',()=>clip(win(f.path))),btn('Хеш',()=>clip(f.sha256)),btn('ID',()=>clip(r.ref+'/'+f.slot)));
    row.append(left,right);files.append(row)
  }
  files.append(note('SHA-256 состава версии'),mk('div','bigcode',r.v.fingerprint));panel.append(files);
  if(key)requestAnimationFrame(()=>panel.querySelector('.part')?.scrollIntoView({block:'center'}))
}
function pair(first,second){
  const rest=index.filter(x=>x.ref!==first.ref&&x.model);
  const candidate=second||rest.find(x=>x.active&&first.rig&&x.rig?.layout===first.rig.layout)||rest.find(x=>x.active)||index.find(x=>x.ref!==first.ref);
  if(!candidate){notify('Нет второй карточки');return}
  openDialog();$('return').textContent='← К карточке';
  $('return').onclick=()=>inspect(references.get(current));
  panel.append(mk('h3','','Сопоставление'));
  const box=mk('div','pairs');
  for(const [i,x] of [first,candidate].entries()){
    const pick=mk('select');pick.setAttribute('aria-label',i?'Второй объект':'Первый объект');
    for(const item of index)option(pick,item.c.title+'  ·  '+item.ref,item.ref);
    pick.value=x.ref;pick.onchange=()=>pair(i?first:references.get(pick.value),i?references.get(pick.value):candidate);
    const side=put(mk('div','pair'),pick,picture(x,false),mk('div','small',x.model?num(x.model.triangles)+' тр.   ·   '+(x.rig?.bones||0)+' костей   ·   '+x.clips.length+' клипов':data.states[x.v.state]),btn('Открыть карточку',()=>showRef(x),'short'));
    box.append(side)
  }
  panel.append(box);
  const a=first.rig,b=candidate.rig;
  let verdict='Для этих моделей нет пары одиночных скелетов.';
  if(!first.model||!candidate.model)verdict='У одной из версий нет 3D-модели.';
  else if(first.primary.sha256===candidate.primary.sha256)verdict='Основные файлы совпали побайтно.';
  else if(a&&b){
    if(!a.unique||!b.unique)verdict='Неоднозначные имена суставов. Нужна ручная сверка.';
    else if(a.layout!==b.layout)verdict='Разные схемы костей. Нужна таблица соответствия.';
    else if(a.bind!==b.bind)verdict='Совпали имена и связи костей. Длины или привязка различаются.';
    else verdict='Схема и привязка костей совпали.';
  }
  panel.append(mk('p','highlight',verdict));
  if(a&&b)panel.append(note('Перед переносом проверьте шаг, опору, траекторию и момент контакта в целевой сцене.'));
  const left=first.model?.clips||{},right=candidate.model?.clips||{};
  for(const k of first.clips){
    const l=data.movement[first.ref]?.[k],r=data.movement[candidate.ref]?.[k];
    if(!l||!r||!l.loop||!r.loop||Math.abs(l.metres-r.metres)<.001)continue;
    panel.append(mk('p','',ru(k)+' за цикл   ·   слева '+num(l.metres)+' м за '+num(left[k].seconds)+' с, справа '+num(r.metres)+' м за '+num(right[k].seconds)+' с.'),
      note('Средняя скорость по траектории клипа — '+num(l.mean_mps)+' и '+num(r.mean_mps)+' м/с. Игровая скорость задаётся отдельно.'))
  }
  for(const [title,values] of [
    ['Совпали имена и ключи',first.clips.filter(k=>right[k]?.digest===left[k].digest)],
    ['Одинаковое имя, разные ключи',first.clips.filter(k=>right[k]&&right[k].digest!==left[k].digest)],
    ['Только слева',first.clips.filter(k=>!right[k])],['Только справа',candidate.clips.filter(k=>!left[k])]]){
    if(values.length)panel.append(mk('p','',title+'  ·  '+values.join(', ')))
  }
}
function guide(){
  openDialog();
  const a=mk('div','about');
  a.append(mk('div','eyebrow','ДОЛЯ ИСКАТЕЛЯ'),mk('h3','','Как пользоваться библиотекой'),
    mk('p','','Введите код из бестиария, например M2-1, название, имя клипа или начало SHA-256. Включите «Все версии», чтобы найти старую сетку. Поиск работает и с е, и с ё.'),
    mk('h4','','Что копировать'),
    mk('p','','DI-0001 указывает на выбранную версию Гончей. DI-0001@v08 фиксирует конкретную версию. DI-0001@v08/glb указывает на файл, DI-0001@v08#run — на движение. Основной путь и ID файла доступны в карточке.'),
    mk('p','','Для полноценного переноса убедитесь, что взяты нужные карты, таблицы и профиль. В Godot для Гончей используйте 60 Гц и отключите оптимизацию ключей.'),
    mk('h4','','Как добавить материал'),
    mk('p','','Сохраните готовые файлы в папке работы. Передайте их в следующем треде мастерской с просьбой сверить хеши и зарегистрировать новую карточку или версию. Для уже известного объекта назовите его ID.'),
    mk('p','','Каталог показывает состояние на момент последней проверки. Решение о выпуске принимается отдельно. Совпадение хешей помогает узнать копии. Путь может быть нужен другой сцене, поэтому каталог ничего не удаляет.'),
    note('Инструкция для треда находится в polyana/ustye/library/README.md. Данные сверяются командой verify.'),
    mk('div','bigcode',data.digest));
  panel.append(a)
}
function update(){
  const q=norm($('search').value.trim()).split(/\s+/).filter(Boolean);
  const isCopy=screen==='copies',isClip=screen==='moves';
  $('page').textContent=({catalog:'Библиотека',moves:'Движения',copies:'Совпадения'})[screen];
  $('stats').textContent=isCopy?'Проверенные пути к одинаковому содержимому. Файлы остаются на местах.':isClip?
    stats.clips+' клипов в основных файлах '+stats.animated+' моделей. Версии сравниваются отдельно.':
    stats.cards+' '+plural(stats.cards,'карточка','карточки','карточек')+'   ·   '+stats.primary_glb+' моделей   ·   '+stats.clips+' клипов   ·   '+stats.versions+' версий';
  for(const n of document.querySelectorAll('nav a'))n.classList.toggle('current',n.id===screen);
  $('history').disabled=isCopy;$('sort').disabled=isCopy;
  const hits=x=>(!$('rig').checked||x.model?.rigs.length)&&(!$('anim').checked||x.clips.length)&&(!$('glb').checked||x.model)&&
    (!$('family').value||x.c.family===$('family').value)&&(!$('state').value||x.v.state===$('state').value);
  let rows=index.filter(x=>($('history').checked||isCopy||x.active)&&(!isClip||x.clips.length)&&hits(x)&&q.every(t=>x.search.includes(t)));
  const matches=new Set();
  if(isCopy){
    for(const [sha,paths] of duplicates)for(const [path,owners] of paths)
      if(owners.some(r=>rows.includes(r)&&q.every(t=>norm([sha,path,r.c.title,r.ref,...r.c.aliases].join(' ')).includes(t))))matches.add(sha);
    rows=rows.filter(x=>x.v.files.some(f=>matches.has(f.sha256)))
  }
  $('kinds').replaceChildren();
  for(const [k,v] of Object.entries({'':'Все разделы',...data.kinds})){
    if(!active.some(x=>x.c.kind===k)&&k)continue;
    const b=btn(v,()=>{chosen=k;update()},chosen===k?'on':'');
    b.dataset.kind=k;b.append(mk('span','',rows.filter(r=>!k||r.c.kind===k).length));$('kinds').append(b)
  }
  rows=rows.filter(r=>!chosen||r.c.kind===chosen);
  const order=$('sort').value;
  if(order==='title')rows.sort((a,b)=>a.c.title.localeCompare(b.c.title,'ru'));
  if(order==='clips')rows.sort((a,b)=>b.clips.length-a.clips.length);
  if(order==='poly')rows.sort((a,b)=>(a.model?.triangles||Infinity)-(b.model?.triangles||Infinity));
  const parts=[];
  let amount=0;
  if(isCopy){
    for(const [sha,paths] of duplicates){
      if(matches.has(sha)&&rows.some(x=>x.v.files.some(f=>f.sha256===sha))){parts.push(dupRow(sha,paths));amount++}
    }
  }else if(isClip){
    for(const x of rows){
      const list=x.clips.filter(k=>q.every(t=>norm(k+' '+ru(k)+' '+x.ref+'#'+k+' '+x.c.title+' '+x.c.family+' '+x.model.clips[k].digest).includes(t)));
      const chosenKeys=list.length?list:x.clips;
      amount+=chosenKeys.length;
      parts.push(moveRow(x,chosenKeys))
    }
  }else{for(const x of rows)parts.push(card(x));amount=rows.length}
  if(!parts.length)parts.push(put(mk('div','blank'),mk('strong','','Совпадений нет'),mk('span','','Уберите часть фильтров или включите все версии.')));
  $('list').className=screen==='catalog'?'':'rows';
  $('list').replaceChildren(...parts);
  $('count').textContent='Найдено '+(isCopy?'групп':isClip?'клипов':$('history').checked?'версий':'карточек')+'   ·   '+amount;
}
function reset(){
  $('search').value=chosen=$('family').value=$('state').value='';
  for(const x of ['rig','anim','glb','history'])$(x).checked=false;
  $('sort').value='id';update()
}
function dismiss(){
  if(root.open)root.close();
  panel.replaceChildren();
  history.replaceState(null,'','#'+screen);
  current='';
}
function route(){
  let value='';
  try{value=decodeURIComponent(location.hash.slice(1))}catch{notify('Неверный код')}
  if(!value||['catalog','moves','copies'].includes(value)){
    screen=value||'catalog';if(root.open)dismiss();update();return
  }
  const [owner,key]=value.split('#');
  const [raw,slot]=owner.split('/');
  const r=references.get(raw)||index.find(x=>norm(x.ref)===norm(raw)||x.active&&[x.c.id,...x.c.aliases].map(norm).includes(norm(raw)));
  if(r){
    inspect(r,key);
    if(slot){
      const ix=r.v.files.findIndex(f=>f.slot===slot);
      const target=panel.querySelectorAll('.file')[ix];
      if(target){target.style.background='#353127';target.scrollIntoView({block:'center'})}
      else notify('Файл не найден в этой версии')
    }
    if(key&&!r.clips.includes(key))notify('Клип не найден в этой версии');
    return
  }
  notify('Неизвестный код. Открыт общий каталог.')
}
option($('family'),'Все семейства','');
for(const t of [...new Set(active.map(x=>x.c.family))].sort((a,b)=>a.localeCompare(b,'ru')))option($('family'),t,t);
option($('state'),'Все стадии','');
for(const [x,t] of Object.entries(data.states))option($('state'),t,x);
for(const id of ['family','state','rig','anim','glb','history','sort'])$(id).onchange=update;
$('search').oninput=update;
$('clear').onclick=reset;
$('guide').onclick=$('about').onclick=guide;
$('close').onclick=dismiss;
root.oncancel=e=>{e.preventDefault();dismiss()};
root.onclick=e=>{if(e.target===root){const box=root.getBoundingClientRect();if(e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom)dismiss()}};
document.addEventListener('keydown',e=>{if(!root.open&&e.key==='/'&&document.activeElement!==$('search')){e.preventDefault();$('search').focus()}});
window.onhashchange=route;
$('stamp').textContent='Сверено '+new Date(data.created).toLocaleString('ru-RU')+'   ·   SHA-256 '+data.digest.slice(0,12);
update();route();
