'use strict'
// В этом макете все экраны читают одно состояние осеннего заказа.
const $=id=>document.getElementById(id)
const {people,support,deals,faces}=game
let z=game.defaults(), tab='town', district='home', year=10, closeup=false, bare=false
let fate=[0,0], results=[], oldFocus=null
const icons={
 town:'M2 21h20M4 20V9l4-3 4 3v11m-5 0v-6h2v6m4-8 4-4 4 4v8h-8M2 10l6-5 4 3m2 1V3h5v6m-2 7h1v2h-1',
 group:'M3 20v-2a5 5 0 0 1 5-5h1a5 5 0 0 1 5 5v2ZM6 7a3 3 0 1 0 6 0 3 3 0 0 0-6 0M15 5a3 3 0 0 1 0 6m2 3a5 5 0 0 1 4 5h-4',
 cave:'M2 20 5 8l7-5 7 5 3 12h-6l-1-7-3-3-3 3-1 7ZM5 20l2-9m11 1 1 8',
 cash:'M3 8a7 3 0 1 0 14 0A7 3 0 1 0 3 8m0 0v9c0 3 7 4 11 2M3 12c0 2 4 3 8 3m6-7v3m-2 5a3.5 3.5 0 1 0 7 0 3.5 3.5 0 1 0-7 0',
 rep:'M4 4h16v12h-8l-5 4v-4H4ZM8 8h8m-8 4h5',
 book:'M12 6C8 3 5 3 2 4v15c4-1 7-1 10 1 3-2 6-2 10-1V4c-3-1-6-1-10 2Zm0 0v14',
 home:'M2 11 12 3l10 8M5 10v11h14V10M10 21v-7h4v7',
 hall:'M4 22V2m1 1h14l-2 5 2 5H5m7-8v6m-3-3h6',
 inn:'M4 18h16M3 7v14m18-9v9M4 13h17v5H4m0-7h5V8H4m7 4V9h6a4 4 0 0 1 4 4',
 bridge:'M2 8v9M22 8v9M3 12h18M8 16a4 4 0 0 1 8 0M3 8h18M2 20l5-1 5 1 5-1 5 1',
 smith:'M3 4h11v5H3zM8 9v9l2 3 2-3V9m2-5 6 2v3h-6M5 14h12l-2 3m2 2h3',
 flask:'M8 3h8m-6 0v6L4 19l1 2h14l1-2-6-10V3M7 14h10',
 shop:'M4 9 6 4h12l2 5v3H4ZM5 12v9h14v-9M9 21v-5h4v5M9 5l-1 7m7-7 1 7',
 cup:'M4 9h13v6a6 6 0 0 1-6 6h-1a6 6 0 0 1-6-6Zm13 1h2a3 3 0 0 1 0 6h-2M7 6l1-2m4 2 1-2',
 arrow:'m9 6 6 6-6 6', close:'M5 5l14 14m0-14L5 19',back:'M19 12H5m6-6-6 6 6 6',
 flag:'M12 2 4 6v6q0 5 8 10 8-5 8-10V6ZM8 12l3 3 5-6',play:'M6 3v18l15-9Z',
 map:'M2 5l7-2 6 3 7-2v15l-7 2-6-3-7 2ZM9 3v15m6-12v15', eye:'M2 12Q12-2 22 12 12 26 2 12Zm7 0a3 3 0 1 0 6 0 3 3 0 1 0-6 0'
}
const icon=(k,n=19)=>`<svg width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[k]}"/></svg>`
const logo=`<svg viewBox="0 0 44 56" width="38" height="51" aria-hidden="true"><path fill="#943f2f" stroke="#e1b779" stroke-width="1.4" d="M4 2h36v51L22 44 4 53Z"/><g stroke="#f8d69c" fill="none" stroke-width="2.2" stroke-linecap="round"><path d="M14 39c1-8 15-15 15-24 0-9-14-9-14 0s15 18 15 24"/><path d="m18 27 7-4M2 5h40"/></g></svg>`
const btn=(a,t,c='action')=>`<button class="${c}" data-a="${a}">${t}</button>`
const range=a=>a[0]===a[1]?String(a[0]):a.join('–')
const rate=n=>n+'%'
const signed=n=>n<0?'−'+(-n):'+'+n
const face=(i,s=65)=>`<span class="portrait" role="img" aria-label="${people[i].n}" style="--size:${s}px;background-position:${i%4*100/3}% ${i<4?0:100}%;${art?'background-image:var(--faces)':''}">${art?'':people[i].n[0]}</span>`
const group=()=>[0,z.guide?4:1,2,3]
const tabs={town:['Город','Устье у Холодной','Земля под слободой'],group:['Отряды','Кто пойдёт вниз','Приглашённые и вольные'],cave:['Лабиринт','Дорога туда и обратно','Лист хранителя карт'],cash:['Экономика','Деньги до отхода барки','Приёмка и расчёт'],rep:['Репутация','Чьё слово в городе весит','Молва и обязательства']}
const plots={
 home:[70,23,'hall','Гильдейский двор','Ваше дело','До последней барки','Головному двору недостаёт 12 монет. Для этого нужно провести через весы товар на 300. Можно заработать на знакомой жиле или подготовить ещё один отряд для VIII яруса.','zoom','Во двор',2],
 mine:[90,11,'cave','Устье','Застава владетеля','Путь знают немногие','Восьмой ярус видела одна команда. Если «Стрижи» повторят путь без неё, гильдия признает право двух отрядов ходить на VIII.','go.cave','Карта ярусов'],
 houses:[40,23,'home','Дома','Частная застройка','Кто останется зимовать','Комната в гостинице годится на месяц. Для семьи нужен дом. Свободный у рынка можно отдать мастерице, которая займётся снаряжением искателей.','pick.cart','Предложить дом',7],
 market:[54,48,'shop','Торг','Рынок и портные','Партия до первой распутицы','Вскрылась старая беда. На пятом промокают мешки. Ружа сошьёт сухие мешки для добычи и подъёмные лямки, если перевезти её семью.','pick.cart','Вызвать Ружу',7],
 gate:[13,51,'bridge','Мост','Скупщики и весы','Серебро на ладонь','Покупатели у моста дают меньше, зато платят сегодня. Недобор в книге ещё не доказывает кражу. Можно ускорить оплату или нанять весовщика.','pick.deal','Условия приёмки',5],
 forge:[82,48,'smith','Кузни','Кузнецы и шорники','Последняя подвода','Привезти трос и вехи для одного выхода обойдётся в 8 монет. Эта же подвода нужна Годану и семье портнихи. Кого оставить ждать?','pick.cart','Решить, что везти',6],
 herb:[81,69,'flask','Алхимики','Лекарский сад','Ещё одна печать','У Милена остался один комплект оберегов. Запасной стоит 4 монеты и защищает от марева в глубине.','pick.charm','Сверить запас',2],
 inn:[45,81,'inn','Гостиницы','Семейный постоялый двор','Дом, за который вы поручились','Девять лет назад здесь был один постоялый двор. Его закладная лежит в головном дворе. Седьмая годовая отметка вернёт вам дом и закрепит землю за жителями.','story','Открыть договор'],
 bath:[27,69,'cup','За банями','Бани, корчмы и бордель','После долгого спуска','Здесь нанимают попутчиков и тратят добычу. Хозяйка слышала, что вольные ищут наличные до барки. Такие вести помогают сделать предложение вовремя.','go.rep','Узнать причину',5],
 tail:[28,43,'group','Вольные','Двор у пристани','«Крачки» идут вдвоём','У Искры с братом свой промысел. Они не примут приказ, но могут за плату сверить путь для вашего отряда.','pick.deal','Говорить с Искрой',5]
}
const early={
 home:[70,22,'hall','Гильдия','Первая осень · 3256 год','Контора над бродом','Вам доверили весы, свод с чужого лабиринта и двух чистильщиков по договору. До первых морозов нужно убедить хотя бы одну ватагу остаться.','zoom','Во двор'],
 mine:[90,11,'cave','Устье','Первая осень','Новый вход','Старые ворота Лусары замурованы. Этот ход нашли в стороне, на склоне. Снизу принесли монету с башенкой.','story','Как всё началось'],
 houses:[43,22,'home','Три семьи','Первые жители','Сено и постой','Жители сдают сеновалы, а у реки просят поставить баню. В этой пробе первая осень показана для сравнения.','late','К десятой осени'],
 gate:[12,52,'bridge','Мост','Обозная дорога','Дорога в Ваделу','Барка и обоз забирают товар. Полная цена за добычу придёт позже. На разнице во времени вырастет целый промысел скупщиков.','late','К десятой осени'],
 inn:[54,80,'inn','Ваш дом','Постоялый двор','Здесь вы выросли','Гильдия прислала вас на одно лето. К осени вы уже поручились семейным домом за деньги на открытие филиала.','story','Мой договор']
}
function header(p) {
 $('head').innerHTML=`<div class="headwrap"><button class="brand" data-a="go.town">${logo}<span>УСТЬЕ<span class="caps">Гильдия искателей</span></span></button>
 <nav class="tabs" aria-label="Основные экраны">${Object.entries(tabs).map(([k,v])=>`<button class="tab" data-a="go.${k}" ${k===tab?'aria-current="page"':''}>${icon(k)}${v[0]}</button>`).join('')}</nav>
 <div class="headerstats"><button data-a="go.cash" class="smallstat"><span class="caps">Касса</span><b>20 м.</b></button><button data-a="go.cash"><span class="caps">План</span><b>88 / 100</b></button><button data-a="story" class="personal" aria-label="Мой договор">${icon('book',19)}<span>Договор</span></button></div></div>`
 $('lead').innerHTML=`<div class="lead"><div><div class="caps">Осень 3265 · Год 10 из 10 &nbsp; / &nbsp; ${tabs[tab][2]}</div><h1>${tabs[tab][1]}</h1></div><div class="lead-right"><p class="dim">21 день до последней барки</p>${btn('presets',icon('map',17)+' Сравнить планы')}</div></div>`
}
function side(p) {
 const label=[
 ['deep','Цель',z.deep?'VIII · Стоянка':'V · Жила'],
 ['guide','Проводник',p.navigator.n],
 ['cart','Подвода',p.s.tag],
 ['deal','Вольные',['По записи','Серебро сразу','Проверка','Разведка'][z.deal]],
 ['charm','Оберег',z.charm?'Запасной · 4 м.':'Штатный']]
 $('side').innerHTML=`<div class="side-head"><div class="split"><div class="caps">Мой договор · 6 из 7 отметок</div><button data-a="story" class="small" style="text-decoration:underline">Условия</button></div>
 <div class="split"><h2>План года</h2><span class="money">88 / 100</span></div>
 <div class="meter"><i style="width:88%"></i><em style="width:${p.stop?0:Math.min(12,p.pay[0]-88)}%"></em></div>
 <div class="small">До выкупа дома остался один удачный год. Нужен товар на 300 монет.</div></div>
 <div class="plan-links">${label.map(([k,a,b])=>`<button data-a="pick.${k}" class="plan-link"><span>${a}</span><b>${b} ${icon('arrow',15)}</b></button>`).join('')}</div>
 <div class="coins"><div class="split"><span>Свободно до барки</span><strong class="${p.free<0?'bad':''}">${p.free} м.</strong></div><div class="small dim">20 в кассе &nbsp;−&nbsp; ${p.cost} расход &nbsp;−&nbsp; ${p.b.hold} в залоге</div></div>
 ${p.stop?`<div class="forecast warn"><h3>Нужно пересмотреть</h3><div class="small">${p.stop}</div></div>`:
 `<div class="forecast"><div class="split"><b>Прогноз</b><span class="money">План ${range(p.pay)} / 100</span></div>
 <div class="metrics"><div><b>${rate(p.success)}</b><small>План</small></div><div><b>${z.deep?rate(p.seal):'—'}</b><small>Путь на VIII</small></div><div><b>${range(p.net)}</b><small>Касса после</small></div></div>
 <div class="small dim">${diagnosis(p)}</div></div>`}
 <div class="ctas"><button class="action filled large" data-a="${p.stop?(p.free<0?'go.cash':'go.cave'):'send'}">${p.stop?'Проверить условия':'Подписать выход'} ${icon('arrow',18)}</button>
 <div class="split">${btn('odds','Откуда числа','action ghost')}${btn('presets','Планы','action ghost')}${btn('reset','Сбросить','action ghost')}</div></div>`
}
function diagnosis(p){
 if(p.net[0]<0)return 'При травме возможна ссуда до '+(-p.net[0])+' м. Гильдия оплатит вынос, но на сезон выберет покупателя сама.'
 if(z.deep&&p.both===100)return z.cart===2?'Все 25 исходов дают план, вторую команду на VIII и новую мастерскую.':'В этой пробе обе цели закрыты. Комплект израсходуется.'
 if(z.deep&&p.hurt)return 'Узкий лаз грозит травмой Веле. Помогут новые лямки или трос.'
 if(z.deep&&p.seal<100)return 'Тонкое место — '+['путь','защита','вынос'].filter((n,i)=>p.base[i]===p.need[i]).join(' и ')+'. Смотрите лист ярусов.'
 if(p.success===100)return 'Год закрыт во всех вариантах пробы. Стоянку на VIII пока знает одна команда.'
 if(z.deal===3&&!z.deep)return 'Разведка отнимет полдня. На знакомой жиле помогут сухие мешки.'
 return 'Если вольные пройдут мимо весов, не хватит двух монет. Проверьте условия расчёта.'
}
function lineMap(initial){
 const houses=Array.from({length:initial?5:66},(_,i)=>{
 const x=initial?[714,515,409,440,366][i]:250+(i*137)%595,y=initial?[120,440,100,132,120][i]:49+((i*73+Math.floor(i/9)*37)%427)
 return `<use href="#hut" x="${x}" y="${y}"/>`}).join('')
 return `<svg aria-hidden="true" viewBox="0 0 1000 562" preserveAspectRatio="xMidYMid slice"><defs><pattern id="trees" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M9 4 2 20h14Z M9 20v8 M25 15l-6 14h12Z" stroke="#58674a" fill="none" opacity=".47"/></pattern><g id="hut" stroke="#6b5034"><rect width="25" height="21" fill="#eccea0"/><path d="M-3 10 5 0h19l4 10z" fill="#9e5537"/><path d="M12 21v-7h6v7"/></g></defs><rect width="1000" height="562" fill="#dfcf9e"/><rect width="1000" height="562" fill="url(#trees)"/><path d="M760 51q-260-59-441 24T215 346Q229 440 457 500T860 403Q954 321 934 175Z" fill="#e1c587" stroke="#948054" opacity=".85"/><g fill="none" stroke="#9e865a" stroke-width="5"><path d="M464 580 515 330 122 287M510 330 669 218 898 88M510 330 413 120M510 330 819 352"/></g><path d="M175-35Q208 121 132 200T102 566" stroke="#558989" stroke-width="70" fill="none"/><path d="M44 290h178" stroke="#895d3d" stroke-width="22"/>${houses}<path d="M800 126 918 5l82 129Z" fill="#929374"/><path d="M863 130Q900 1 935 130Z" fill="#2c3b38"/></svg>`
}
function town(){
 const set=year===1?early:plots
 if(!set[district])district='home'
 let [x,y,ic,name,subtitle,title,txt,act,cta,f]=set[district]
 if(closeup){
  subtitle='Крупный план · '+(year===1?'первая осень':'обжитой двор')
  title=year===1?'Трое вернулись с четвёртого':'Человек, которого когда-то вынесли'
  txt=year===1?'Милена, самого молодого, привели под руки. Вы отдали целителю деньги на починку крыши. В дождь писарь сидел с тазом.':'У колодца Милен показывает новичку, как вязать петлю для подъёма. Сейчас он держит обереги всей четвёрки.'
  act=year===1?'late':'person.2';cta=year===1?'Спустя годы':'Карточка Милена';f=2
 }else if(year===10&&z.cart===2&&['houses','market'].includes(district)){
  title='Дом отложен для Ружи';txt='После подписи мастерская появится в городе. На пятом сохранится дополнительная партия на 50, на восьмом пригодятся лямки.';cta='Сменить решение'
 }
 const img=closeup?(year===1?0:1):(year===1?3:2)
 return `<div class="paper"><div class="scene">
 ${art?`<img src="${art[img]}" alt="${closeup?'Гильдейский двор':'Поселение у реки'}, ${year===1?'первый год':'десятый год'}">`:lineMap(year===1)}
 <div class="scene-controls">${[[1,'Первая осень'],[10,'Десятая']].map(([i,n])=>btn('year.'+i,n,year===i?'on':'')).join('')}</div>
 ${!closeup&&!bare?Object.entries(set).map(([k,v])=>`<button class="marker ${k===district?'on':''}" style="left:${v[0]}%;top:${v[1]}%" data-a="loc.${k}" title="${v[3]}" aria-label="${v[3]}" aria-pressed="${district===k}">${icon(v[2],17)}<span>${v[3]}</span></button>`).join(''):''}
 ${closeup?btn('zoom','← К поселению','viewmode'):btn('bare',bare?'Показать места':'Убрать метки','viewmode')}
 </div>
 ${!closeup?`<div class="pinlist">${Object.entries(set).map(([k,v])=>btn('loc.'+k,v[3],district===k?'on':'')).join('')}</div>`:''}
 <div class="district">${f!==undefined&&year!==1?face(f,70):''}<div class="grow"><div class="caps">${subtitle}</div><h3>${title}</h3><p>${txt}</p></div>${btn(act,cta+' '+icon('arrow',16))}</div></div>
 ${year===1?`<p class="small dim guide">Воспоминание. Приказы и счета справа относятся к десятому году. Переключение вида не изменит план.</p>`:''}`
}
function axes(p){
 const why=[p.navigator.n+' '+p.navigator.v+(z.cart===1?' · Годан +2':z.cart===3?' · вехи +1':'')+(z.deal===3?' · лист +2':''),'Милен 3 · печати +1'+(z.charm?' · запас +1':''),'Пара 4'+(z.guide?'':' · вместе +1')+(z.cart===2?' · лямки +2':z.cart===3?' · трос +1':'')]
 return `<div class="axes">${p.names.map((n,i)=>`<div class="axis ${p.base[i]<p.need[i]?'bad':''}"><label>${n}</label><b>${p.base[i]} / ${p.need[i]}</b><small>${why[i]}</small></div>`).join('')}</div>`
}
const entry=i=>`<button class="face-entry" data-a="person.${i}">${face(i,67)}<div class="grow"><b>${people[i].n}</b><p>${people[i].job} · ${people[i].age} г.</p><div class="small dim">Сила ${people[i].p} · Навык ${people[i].v} · Рост ${people[i].growth}</div></div>${icon('arrow',15)}</button>`
function parties(p) {
 const alt=z.guide?1:4
 return `<div class="stack">
 <section class="paper pad stack">
 <div class="split wrap"><div><div class="section-heading">Приглашённые · договор на сезон</div><h2>«Стрижи» &nbsp; <span class="tag ${z.guide?'alt':''}">${z.guide?'Новая связка':'Сыграны'}</span></h2></div>${btn('pick.guide','Сменить проводника')}</div>
 <div class="dim small">Двор выбирает оплаченный маршрут и снабжение. Старший решает, кто войдёт в связку и когда разворачиваться.</div>
 <div class="cols2">${group().map(entry).join('')}</div>
 ${axes(p)}
 <p class="small">${z.guide?'Дирр лучше читает путь, но у него другие знаки. Бонус к выносу пропал. Для VIII нужны лямки или трос.':'Из 11 общих выходов последние четыре прошли без срыва. Вела знает сигналы Ярины. Это даёт +1 к выносу.'}</p>
 <div class="split wrap"><span class="dim small">В каждой паре слева стоит оценка группы, справа — требование яруса.</span>${btn('go.cave','Карта ярусов '+icon('arrow',15),'action inline')}</div></section>
 <div class="cols2"><section class="paper pad stack">
 <div class="section-heading">Вольные · парой</div><div class="row">${face(5,57)}<div><h3>«Крачки»</h3><div class="small dim">Искра и её брат · 16 выходов</div></div></div>
 <p class="small">Сами берут верхнюю жилу. Им можно предложить разведку или быстрый расчёт. Приказ изменить состав они не примут.</p>
 <div class="split">${btn('person.5','Искра','action inline') }${btn('pick.deal','Условия','action inline filled')}</div></section>
 <section class="paper pad stack"><div class="section-heading">Вне состава · проводник</div><div class="row">${face(alt,57)}<div><h3>${people[alt].n}</h3><div class="small dim">Ориентирование ${people[alt].v} из 5</div></div></div>
 <p class="small">${z.guide?'Ярина останется у карт. До подписи её можно вернуть в строй и не платить за замену.':'Согласен на один спуск. Просит 4 монеты и последнее слово в выборе пути. Радко принимает условие.'}</p>
 <div class="split">${btn('person.'+alt,'О человеке','action inline') }${btn('pick.guide','Сравнить','action inline filled')}</div></section></div></div>`
}
function mapSvg() {
 const ink='#f2d697', muted='#82aea1'
 const n=(x,y,nm,sub,on,top=false)=>`<g transform="translate(${x} ${y})"><circle r="12" fill="${on?ink:'#15312f'}" stroke="${on?'#feefbb':muted}" stroke-width="2"/><circle r="4" fill="${on?'#574931':muted}"/><text font-size="21" font-family="Georgia,serif" text-anchor="middle" fill="${on?'#ffe9b6':'#cbdacd'}" y="${top?-43:37}">${nm}</text><text font-size="15" text-anchor="middle" fill="#b9cbbe" y="${top?-22:57}">${sub}</text></g>`
 let lines=''
 for(let i=0;i<9;i++){
  lines+=`<path d="M-20 ${29+i*10} Q130 ${86+i*12} 200 ${24+i*12} T460 ${52+i*12} T805 ${40+i*18}" fill="none" stroke="#90aa98" stroke-width="1" opacity=".14"/>
 <path d="M-20 ${191+i*11} Q100 ${156+i*11} 200 ${202+i*11} T490 ${168+i*12} T800 ${160+i*13}" fill="none" stroke="#90aa98" stroke-width="1" opacity=".13"/>`}
 return `<svg role="img" aria-label="От входа по постоянным местам до третьего яруса. Развилка ведёт к пятой жиле или через марево к восьмой стоянке." viewBox="0 0 760 278">
 ${lines}<g stroke-width="4" fill="none" stroke-linecap="round">
 <path stroke="${ink}" d="M63 136 Q149 157 186 115T323 144"/>
 <path stroke="${!z.deep?ink:muted}" d="M323 144 C392 156 415 218 550 211" stroke-dasharray="9 9"/>
 <path stroke="${z.deep?ink:muted}" d="M323 144 Q430 62 481 96T666 97" stroke-dasharray="${z.deal===3?'14 5':'7 10'}"/>
 <path stroke="${muted}" d="M323 144 Q328 118 352 72 M346 61l14 14m-14 0 14-14" stroke-width="2"/>
 </g>
 ${n(63,136,'Устье','застава',true,true)}${n(186,115,'II · Ворота','высечены в скале',true)}
 ${n(323,144,'IV · Развилка',z.deal===3?'свежий лист':'ходы меняются',true)}
 ${n(550,211,'V · Жила','обычный груз',!z.deep)}
 ${n(481,96,'VI · Марево','обереги',z.deep,true)}
 ${n(666,97,'VIII · Стоянка','одна подпись',z.deep)}
 <g transform="translate(705 215)" stroke="#d3bb89" fill="none"><circle r="25" opacity=".5"/><path d="M0-32V32M-32 0H32 M0-25 6 0 0 25-6 0Z"/><path fill="#d3bb89" d="M0-25V0H6Z"/></g></svg>`
}
function caves(p){
 return `<div class="paper">
 <section class="routepaint"><div class="split"><span class="caps">Старый лабиринт · Лист III</span><span class="small">10-я осень</span></div>${mapSvg()}<div class="split wrap small"><span>━━ &nbsp; Чернила · постоянное место</span><span>┄ ┄ &nbsp; Уголь · ход может смениться</span></div></section>
 <section class="pad stack"><div class="split wrap"><h2>${z.deep?'Восьмой ярус':'Пятый ярус'}</h2>${btn('pick.deep','Выбрать цель')}</div>
 <p>${z.deep?'Старший первого отряда собирается на покой. Нужен второй отряд со своим старшим. При удаче он принесёт товар на 250–300 и подтвердит дорогу. Если придётся свернуть, возьмёт на 150.':'Обычный товар на 200. В мешках Ружи вынесут на 250. На этом знакомом участке отряд справится без сюрпризов в рамках пробы.'}</p>
 ${axes(p)}
 <div class="small dim">В каждой паре даны подготовка и требование. Для согласия капитана достаточно равенства. На VIII запас в одно деление спасёт при осложнении.</div>
 <div class="cols2"><div class="summary"><h3>Кто был до нас</h3><p>${z.deal===3?'Искра даст свежую сверку верхней развилки. «Стрижи» сберегут время для проверки дальней дороги. Путь +2.':'Последняя запись о развилке сделана месяц назад. Вольные могут проверить её до того, как пойдут «Стрижи».'}</p><div class="below">${btn('pick.deal','Уговор с вольными','action inline')}</div></div>
 <div class="summary"><h3>Что идёт следом</h3><p>${z.cart===0?'Подвода ждёт у ворот. В случае травмы вывоз оплачен.':'Подвода занята. При травме срочный вывоз обойдётся в 6 монет.'} Вынос своих оплачивается всегда.</p><div class="below">${btn('pick.cart','Расписать подводу','action inline')}</div></div></div></section></div>`
}
function economy(p){
 const share=a=>p.stop?'—':range(a).replaceAll('.',',')+' м.'
 const money=(k,d=1)=>p.stop?'—':range([p.volume[0]*d/100,p.volume[1]*d/100])
 const rows=[['Искатели',70,'Доли до личных расходов','#28675b'],['Владетель',20,'Пошлина на заставе','#a1653b'],['Головной двор',4,'Идёт в годовой план','#923f2c'],['Филиал',6,'Остаётся в кассе','#bf983e']]
 return `<div class="paper pad stack">
 <div class="split wrap"><div><div class="section-heading">Выручка двух отрядов</div><h2>Сколько покажут весы</h2></div>${btn('pick.deal','Условия для вольных')}</div>
 <p class="dim">Пошлина владетеля и взнос гильдии считаются от полной учтённой стоимости. Взнос в 10% делится между дворами.</p>
 <div class="multicolor">${rows.map(r=>`<i style="--share:${r[1]};--shade:${r[3]}"></i>`).join('')}</div>
 <table class="table"><thead><tr><th>Получатель</th><th>Доля</th><th>С сотни</th><th>В этом плане</th></tr></thead><tbody>
 ${rows.map(([t,d,u,c])=>`<tr><td><span style="color:${c}">◆</span> ${t}<em>${u}</em></td><td>${d}%</td><td>${d}</td><td>${money(t,d)}</td></tr>`).join('')}
 <tr class="total"><td>Всё учтено</td><td>100%</td><td>100</td><td>${p.stop?'—':range(p.volume)}</td></tr></tbody></table>
 <div class="summary"><h3>Сколько достанется каждому</h3>
 <div class="split wrap"><span>«Стрижи» · четверо</span><b>${share(p.hiredShare)}</b></div>
 <div class="split wrap"><span>«Крачки» · двое</span><b>${share(p.freeShare)}</b></div>
 <p class="dim small">Делим 70% записанной добычи каждого отряда поровну. Отдельная плата за разведку и проводника, ремонт и постой сюда не входят.</p></div>
 <div class="cols2"><div class="summary"><h3>До выхода</h3>
 ${[['Свои деньги',20],['Подвода и заказ',-p.s.pay],['Вольные',-p.b.pay],['Замена и оберег',-(z.guide*4+(z.charm?4:0))],['В залоге',-p.b.hold]].map(a=>`<div class="split"><span>${a[0]}</span><b>${a[1]}</b></div>`).join('')}
 <div class="rule"></div><div class="split"><b>Свободно</b><span class="statnum ${p.free<0?'bad':''}">${p.free}</span></div></div>
 <div class="summary"><h3>После барки</h3>
 <div class="split"><span>Свободно</span><b>${p.free}</b></div><div class="split"><span>Возврат залога</span><b>+${p.b.hold}</b></div><div class="split"><span>Местные 6%</span><b>${money(0,6)}</b></div><div class="split"><span>Содержание в разгар сезона</span><b>−12</b></div><div class="split"><span>Срочный вывоз</span><b>${!p.stop&&p.outcomes.some(o=>o.rescue)?'0 либо −6':'0'}</b></div>
 <div class="rule"></div><div class="split"><b>Остаток</b><span class="statnum">${p.stop?'—':range(p.net)}</span></div></div></div>
 <p class="small dim">Залог вернётся с баркой. Домашнее серебро не засчитывают как выработку. План требует настоящей продажи. Все суммы и доли здесь пробные.</p></div>`
}
function reputation(p){
 const t=[
 [5,'Вольные искатели','Искра хочет отдать задаток за дом до ледостава.', ['Пока ждёт расчёта. Может отнести товар под мост.','Останется зимовать и расскажет, что здесь платят вовремя.','Взвесит товар при свидетеле. Прежде чем вернуться, узнает условия у соседей.','Покажет развилку и передаст лист. Расчёт сразу.'][z.deal],'pick.deal','Обсудить оплату'],
 [7,'Городские мастера','Ружа и две ученицы пока живут на другом берегу.',z.cart===2?'Местный дом закрепят за мастерской. Две ученицы научатся шить страховочные лямки.':'В соседнем стане ей предлагают дом. Принимать решение нужно сейчас.','pick.cart','Предложить место'],
 [0,'Люди вашего двора','Радко обещал научить Милена выводить смену.',z.guide?'В путь позвали Дирра. На новом языке сигналов Веле непривычно.':'Старый состав в сборе. Вела помнит, как Ярина вытянула её из осыпи.','pick.guide','Состав отряда'],
 [6,'Старики и ученики','Годан ушёл из глубины, но знает обход.',z.cart===1?'Сядет за карты и покажет ход. За приёмку по-прежнему отвечает весовщик.':'Наставнику можно предложить работу над картами, не доверяя ему кассу.','pick.cart','Позвать наставника']]
 return `<div class="stack"><div class="paper pad stack"><h2>Что о нас расскажут</h2><p class="dim">Пока вы не подписали заказ, здесь видно, кто и на что рассчитывает. После выхода люди запомнят, как вы с ними поступили.</p><div class="cols2">${t.map(([i,title,a,b,c,d])=>`<div class="summary stack"><div class="row">${face(i,57)}<div><div class="section-heading">${title}</div><h3>${people[i].n}</h3></div></div><div>${a}</div><p class="good">${b}</p><div class="split wrap">${btn('person.'+i,'О человеке','action inline') }${btn(c,d,'action filled inline')}</div></div>`).join('')}</div></div>
 <div class="paper pad"><div class="split wrap"><h3>Гильдия и владетель</h3>${btn('story','Условия поручительства','action inline')}</div><p class="below">Гильдия ждёт 100 монет за год. Владетель уже получает пятую долю с каждого учтённого груза. Вторая команда на VIII даст городу запасной путь заработка, если первая уйдёт.</p></div></div>`
}
const presetList=[
 ['Успеть к барке','Знакомая жила и быстрый расчёт с вольными. Двор сохранит весь заработок.',{deal:1}],
 ['Положиться на мастера','В город приезжают Ружа и две ученицы. Больше груза со знакомой жилы.',{cart:2}],
 ['Прочитать старую карту','Наставник показывает дорогу. Остальные деньги берегут на следующий сезон.',{deep:true,cart:1,charm:true}],
 ['Подготовить второй отряд','Короткая разведка вольных, вехи с тросом и дополнительный оберег.',{deep:true,cart:3,deal:3,charm:true}],
 ['Открыть мастерскую и путь','Все свободные деньги пойдут на мастерскую, разведку и оберег.',{deep:true,cart:2,deal:3,charm:true}]
]
function render(){
 const p=game.analyze(z)
 header(p)
 $('view').innerHTML=({town,group:parties,cave:caves,cash:economy,rep:reputation})[tab](p)
 side(p)
}
function modal(title,intro,body,wide=false){
 const el=$('dialog')
 if(!el.open)oldFocus=document.activeElement?.dataset?.a
 el.classList.toggle('wide',wide)
 el.innerHTML=`<div class="dialog-top"><div><div class="caps">${intro}</div><h2 id="modalName">${title}</h2></div><button class="iconbtn" data-a="close" aria-label="Закрыть">${icon('close',18)}</button></div><div class="dialog-body stack">${body}</div>`
 if(!el.open)el.showModal()
 el.scrollTop=0
 el.querySelector('button').focus({preventScroll:true})
}
function shut(){
 if($('dialog').open)$('dialog').close()
}
function restore(){
 if(oldFocus)document.querySelector('[data-a="'+oldFocus+'"]')?.focus({preventScroll:true})
 oldFocus=null
}
function picker(k) {
 const opts={
  deep:['Куда вести «Стрижей»','Последний выход · 21 день',[
   {n:'V · Старая жила',fee:'200–250',p:'Путь знаком. Груз на 200 монет, с мешками Ружи на 250. Дорогу на VIII по-прежнему знает только одна команда.'},
   {n:'VIII · Немая стоянка',fee:'150–300',p:'Нужны путь 5, защита 4 и вынос 5. При успехе — вторая подпись и груз на 250–300. Если придётся свернуть, возьмут на 150.'}]],
  guide:['Кто ведёт связку','«Стрижи» · По согласованию с Радко',[
   {n:'Оставить Ярину',pay:0,p:'Путь 4. Знакомые сигналы дают +1 к выносу. С отрядом одиннадцать спусков.',i:1},
   {n:'Пригласить Дирра',pay:4,p:'Путь 5. Просит последнее слово на развилках. Старый бонус к выносу пропадёт. Группа останется из четырёх.',i:4}]],
  cart:['Кому отдать подводу','Свободна одна поездка до барки',support],
  deal:['О чём условиться с вольными','«Крачки» · Искра и её брат',deals],
  charm:['Второй оберег','Последний запас алхимика',[
   {n:'Положиться на обычную связку',pay:0,p:'Защита 4. На V хватает с запасом. На VIII в густом мареве придётся повернуть.'},
   {n:'Докупить оберег',pay:4,p:'Защита 5. Поможет сберечь силы на обратный путь даже в густом мареве.'}]]
 }
 const [a,b,o]=opts[k]
 modal(a,b,`<div class="choice">${o.map((v,i)=>{
 const alt={...z,[k]:['charm','deep'].includes(k)?!!i:i},q=game.analyze(alt)
 return `<button data-a="choose.${k}.${i}" class="option ${i===+z[k]?'active':''}" aria-pressed="${i===+z[k]}"><span class="radio"></span>${v.i!==undefined?face(v.i,55):''}<div class="grow"><div class="split wrap"><strong>${v.n}</strong><span class="money">${v.fee|| (v.hold?v.hold+' в залоге':v.pay?v.pay+' м.':'Без затрат')}</span></div><p>${v.p}</p><p><small class="${q.stop?'bad':'good'}">${q.stop?(q.free<0?'Не хватит '+(-q.free)+' м.':'Отказ старшего · '+q.lacks.join(', ')):'План '+rate(q.success)+' · после барки '+range(q.net)+' м.'+(alt.deep?' · путь '+rate(q.seal):'')}</small></p></div></button>`}).join('')}</div>
 <p class="dim small">Прогноз меняет только это условие. Можно выбрать вариант с нехваткой и затем поправить остальные решения до подписи.</p>`)
}
function person(i){
 const a=people[i]
 modal(a.n,a.job+' · '+a.age+' г.',`<div class="start">${face(i,116)}<div class="grow"><div class="section-heading">Склад и привычки</div><h3>${a.nature}</h3><div class="below">${a.story}</div></div></div>
 <div class="cols2"><div class="summary"><span class="statnum">${a.p} / 5</span>Сила</div><div class="summary"><span class="statnum">${a.v} / 5</span>${a.skill}</div><div class="summary"><span class="statnum">${a.level} / 5</span>Снаряжение · ${a.kit}</div><div class="summary"><span class="statnum">${a.growth}</span>Темп роста</div></div>
 <p class="dim small">Оценка двора. В этом выходе считаются ведущий навык, защита Милена и сила страхующей пары. Снаряжение указано по качеству. Темп роста и история относятся к замыслу длинной партии.</p>
 ${btn(i===5?'pick.deal':i===6||i===7?'pick.cart':i===2?'pick.charm':'pick.guide',i===5?'Поговорить об условиях':i===6||i===7?'Решить, кого привезти':i===2?'Выбрать оберег':'Выбрать проводника','action filled')}`)
}
function presets(){
 const add=results.length?`<div class="rule"></div><h3>Последние пробы на этой странице</h3><div class="choice">${results.map((r,i)=>`<button data-a="repeat.${i}" class="option"><div class="grow"><strong>${r.z.deep?'VIII':'V'} · ${support[r.z.cart].tag} · ${r.z.guide?'Дирр':'Ярина'}</strong><p>${r.o.card.n} · план ${r.o.progress}/100 · осталось ${r.o.balance} м. · ${r.o.stamped?'две команды на VIII':'одна команда на VIII'}</p></div>${icon('arrow')}</button>`).join('')}</div>`:''
 modal('Пять способов вести дело','Сравнение на одних условиях',`<p>Выберите замысел. Всё можно изменить до подписи. План сохраняет дом. Два отряда на VIII помогут городу пережить уход ветеранов.</p><div class="choice">${presetList.map(([t,d,s],i)=>{
 const o=game.analyze({...game.defaults(),...s})
 return `<button data-a="preset.${i}" class="option"><div class="grow"><strong>${t}</strong><p>${d}</p><p><b class="good">План ${o.success}% &nbsp;·&nbsp; VIII ${o.seal}% &nbsp;·&nbsp; останется ${range(o.net)} м.</b></p></div>${icon('arrow')}</button>`}).join('')}</div>${add}`)
}
function odds(){
 const p=game.analyze(z)
 modal('Откуда берётся прогноз','Проверяемая модель · только этот выход',`<p>На столе 25 равновероятных сочетаний. Пять условий внизу и пять вариантов приёмки. Каждая клетка даёт 4 процентных пункта. Это учебная колода, без статистики реальных игроков.</p>
 ${axes(p)}
 <p>Путь задаёт проводник. Защиту даёт навык Милена плюс комплект печатей. Для выноса берём меньшую силу двух страхующих, Радко и Велы, и прибавляем сыгранность и снаряжение.</p>
 <p>До выхода Радко требует закрыть все три условия. Если неожиданность опустит хотя бы одно ниже порога в пути, отряд отступит с товаром на 150. При срыве выноса Вела пострадает. На пятом ярусе в этой пробе добыча известна заранее.</p>
 ${p.stop?`<p class="bad">${p.stop}</p>`:`<table class="table"><thead><tr><th>В глубине</th><th>Наша добыча</th><th>План года</th><th>VIII</th></tr></thead><tbody>
 ${faces.map((card,k)=>{
 const o=p.outcomes[k*5],q=p.outcomes[k*5+1]
 return `<tr><td>${z.deep?card.n:'Жила '+(k+1)}<em>${z.deep?['вынос −1','путь −1','защита −1','без сдвига','товар +50'][k]:'без сдвига'}</em></td><td>${o.harvest}</td><td>${range([o.progress,q.progress])}</td><td>${o.stamped?'да':'—'}</td></tr>`}).join('')}</tbody></table>
 <div class="summary">Выполнить план удаётся в <b>${p.success/4} из 25</b> сочетаний. Подтвердить VIII ярус — в <b>${p.seal/4} из 25</b>. Сделать оба дела — в <b>${p.both/4} из 25</b>. Травма Велы — в <b>${p.hurt/4} из 25</b>.</div>`}
 <p>У «Крачек» по записи в четырёх вариантах из пяти учтут 100, в одном — 50. Быстрый расчёт и второй весовщик в этой задаче дают 100. Разведка гарантирует 50 и улучшает путь. В полной игре недовес сам по себе не доказывает умысел.</p>
 <p class="small dim">Первая раздача специально показывает узкий лаз и риск недобора. Новую пару можно вытянуть после отчёта. «Те же условия» оставит обе карты на столе для честного сравнения.</p>
 ${btn('presets','Сравнить планы','action filled')}`,true)
}
function story(){
 modal('Чья земля под нашим домом','Грамота на десять лет · вариант «Право на город»',`<div class="quote">У матери был вопрос. «Если я поставлю новую печь, десять лет она будет моя. А на одиннадцатый год чья?»</div>
 <p>В 3256 году на холме над семейным постоялым двором открыли новый вход в старый лабиринт. Вы были младшим писарем. Старшие отказались вести пустой филиал. Вы предложили дом в залог и взяли на себя книги.</p>
 <p>Владетель отвёл землю на десять лет. Головной двор выдал аванс под залог вашего дома и обязался выкупить участки для жителей, если семь раз из десяти филиал выполнит годовой план. Для искателей это право остаться здесь с семьями. Для вас — дом без закладной и собственное место старшины.</p>
 <div class="summary"><div class="section-heading">Десятая осень</div><h3>Есть шесть отметок. Нужна седьмая.</h3><p>До барки 21 день. Головной двор уже получил 88 из 100 монет. Ему идёт 4% учтённого товара. Осталось показать на весах ещё 300.</p></div>
 <p><b>Если план выполнен.</b> Ваш дом и участки освобождаются от залога и временного отвода. Если с VIII вернётся ещё одна команда, старший сможет уйти на покой, не унося с собой промысел города.</p>
 <p><b>Год сорван.</b> Постоялый двор забирают в счёт поручительства. Землю отдают в откуп. Город остаётся на месте, но хозяева домов теперь арендаторы. Вы можете принять работу у нового хозяина.</p>
 <p class="small dim">Это предложенная история для игры. В пробе разыгрывается последний заказ одной из возможных партий. Ранний вид города — воспоминание.</p>
 ${btn('presets','Сравнить пять планов','action filled')}`)
}
function help(){
 modal('Как попробовать','Устье · авторский макет',`<p>Вы глава филиала. Начните с карты или нажмите «Сравнить планы». Ваша цель — седьмой удачный год. Более трудная задача — ещё и провести вторую независимую команду на VIII ярус.</p>
 <div class="summary"><h3>Один эксперимент</h3><p>Выберите VIII ярус. Закажите у вольных разведку. Смените Ярину на Дирра, затем взгляните на вынос. Верните Ярину или поставьте на подводу трос. Посмотрите, сколько останется в кассе.</p></div>
 <p>Пять экранов меняют один заказ. Нажмите на строку решения справа или на место в городе. На узком экране решения стоят под картой. Изменить план можно до подписи. После неё сравните итоги при тех же событиях.</p>
 <p>Прогноз вычисляется заново при каждом изменении. В нём нет скрытых поправок. Для первого и последнего года подготовлены отдельные эскизы. Время, рост персонажей, последствия репутации и следующие сезоны в этой пробе не симулируются.</p>
 <p class="small dim">Проба работает без сети. Обновление страницы очищает историю. Сведения о счёте и источниках находятся рядом с исходниками макета.</p>
 <div class="split wrap">${btn('story','Личная цель') }${btn('odds','Формулы') }${btn('presets','Выбрать план','action filled')}</div>`)
}
function result(){
 const o=game.run(z,...fate)
 if(o.blocked){render();return}
 results.unshift({o,z:{...z},fate:[...fate]});results=results.slice(0,6)
 const lesson=o.failed===2?'Травму предотвратили бы лямки или трос. Подвода уменьшает расходы на вывоз, но не страхует саму Велу.':o.failed===1?'Запасная печать дала бы ещё одно деление защиты.':o.failed===0?'Устойчивый обход Годана или разведка дали бы запас по пути.':
 o.short?'При быстром расчёте или втором взвешивании через весы прошла бы ещё партия на 50. Головной двор получил бы на 2 монеты больше.':
 o.ok&&!o.stamped?'Договор исполнен. Попробуйте сохранить его и провести вторую команду к стоянке.':o.ok?'У обеих команд теперь есть дорога. Сравните, какой капитал останется в городе.':'Заранее сравните товар вольных и груз своей группы. Вместе нужно 300.'
 const summary=o.ok?(o.stamped?'Слобода закреплена. Промысел не зависит от одной команды.':'Дом вернулся вашей семье. Земля под слободой выкуплена. В глубине город ещё зависит от одного отряда.'):'Дом отходит по закладной. Жители становятся арендаторами. Филиал перейдёт под надзор откупщика.'
 modal(o.ok?'Седьмая отметка':'В книге шесть отметок','Барка ушла · '+o.card.n,`<div class="quote">${summary}</div>
 <div class="cols3">${[['План года',o.progress+' / 100'],['Касса',o.balance+' м.'],['Два отряда на VIII',o.stamped?'Есть':'Нет']].map(([a,b])=>`<div class="summary"><small>${a}</small><div class="result-money">${b}</div></div>`).join('')}</div>
 <div class="start">${face(o.failed===2?3:z.guide?4:1,60)}<div><h3>«Стрижи» · ${o.harvest} м.</h3><p>${o.card.t} ${o.trip}</p></div></div>
 <div class="start">${face(5,60)}<div><h3>«Крачки» · ${o.reported} м.</h3><p>${o.freeStory}</p></div></div>
 <div class="summary stack"><b>Разделили товар на ${o.volume} монет</b><div>Искателям ${o.keep}, владетелю ${o.owner}, головному двору ${o.main}, в филиале ${o.local}.</div>
 <div>Свои 20 − ${o.cost} подготовка + ${o.local} приход − 12 содержание${o.rescue?' − 6 срочный вывоз':''} = <b>${o.balance}</b>. ${o.b.hold?'Залог вернулся полностью.':''}</div>
 ${o.advance?'<div class="bad">В кассе пусто. Гильдия покрыла недостачу в '+o.advance+' м. Теперь следующий сезон покупателя выбирает она. Отрицательный остаток показывает долг.</div>':''}
 ${z.cart===2?'<div>Ружа и ученицы остались в городе. При следующем заказе мастерская уже здесь.</div>':''}
 </div>
 <div><div class="section-heading">Что определило итог</div>${lesson}</div>
 <div class="cols2">${btn('same','Изменить план · те же карты','action filled') }${btn('draw','Вытянуть новую пару')}</div>
 <div class="split wrap">${btn('presets','Сравнить с другими пробами','action ghost') }${btn('odds','Все исходы','action ghost')}</div>`,true)
}
function doAction(a){
 const [op,v,num]=a.split('.')
 if(op==='close'){shut();return}
 if(op==='story'){story();return}
 if(op==='help'){help();return}
 if(op==='odds'){odds();return}
 if(op==='presets'){presets();return}
 if(op==='pick'){picker(v);return}
 if(op==='person'){person(+v);return}
 if(op==='send'){result();return}
 if(op==='draw'){
  const prev=fate.join('-')
  do{fate=[Math.floor(Math.random()*5),Math.floor(Math.random()*5)]}while(prev===fate.join('-'))
  result();return
 }
 const previousX=document.querySelector('.pinlist')?.scrollLeft
 if(op==='go'){tab=v;if(v==='town'){district='home';year=10;closeup=false;bare=false}}
 if(op==='loc'){district=v;bare=false}
 if(op==='year'||op==='late'){year=op==='late'?10:+v;district='home';bare=false}
 if(op==='zoom'){closeup=!closeup;bare=false;district='home'}
 if(op==='bare')bare=!bare
 if(op==='preset')z={...game.defaults(),...presetList[+v][2]}
 if(op==='repeat'){z={...results[+v].z};fate=[...results[+v].fate]}
 if(op==='reset'){z=game.defaults();fate=[0,0]}
 if(op==='choose')z[v]=['charm','deep'].includes(v)?!!(+num):+num
 shut()
 render()
 if(previousX&&op==='loc')document.querySelector('.pinlist').scrollLeft=previousX
 if(op==='go')window.scrollTo(0,0)
 else if(['preset','repeat','same'].includes(op)&&window.innerWidth<=1000)$('side').scrollIntoView({block:'start'})
 else if(['year','zoom','loc','bare'].includes(op))document.querySelector('[data-a="'+a+'"]')?.focus({preventScroll:true})
 const q=game.analyze(z)
 $('voice').textContent=q.stop||'Шанс выполнения плана '+q.success+' процентов. Касса после барки '+range(q.net)+'.'
}
document.addEventListener('click',ev=>{
 const a=ev.target.closest('button[data-a]')
 if(a)doAction(a.dataset.a)
 if(ev.target===$('dialog')){
  const r=ev.target.getBoundingClientRect()
  if(ev.clientX<r.left||ev.clientX>r.right||ev.clientY<r.top||ev.clientY>r.bottom)shut()
 }
})
$('dialog').addEventListener('close',restore)
if(art){
 // Короткие ссылки подходят и для больших листов портретов в локальной сборке.
 for(const [k,value] of art.entries()){
  const b64=value.slice(value.indexOf(',')+1)
  const bytes=Uint8Array.fromBase64?Uint8Array.fromBase64(b64):Uint8Array.from(atob(b64),c=>c.charCodeAt(0))
  art[k]=URL.createObjectURL(new Blob([bytes],{type:'image/png'}))
 }
 document.documentElement.style.setProperty('--faces','url("'+art[4]+'")')
}
render()
