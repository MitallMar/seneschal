function marketDesk(b){
  const sold=b.sales.reduce((z,s)=>z+s.price,0),paid=b.bought.reduce((z,p)=>z+p.paid,0)
  const tabs=flow(toggle('bench:offers','Купить',ui.bench==='offers')+toggle('bench:sale','Продать или обменять',ui.bench==='sale')+toggle('bench:journal','Происхождение',ui.bench==='journal'))
  const header=bar('Рынок сведений','Торговля листами',line('value','Сравнить выгоду'))+tabs
  const side='<div class="eyebrow">Касса отряда</div><h2>'+money(b.coins)+'</h2>'+
    numberRow([['За покупки',money(paid)],['За листы',money(sold)],['Доверие',b.trust+' / 100']])+
    block('<h3>Чем ценен лист</h3><p>Цена зависит от возраста, имени продавца и вашего доверия. Приёмщик не заплатит второй раз за тот же источник.</p>')+
    block('<h3>Богатая жила</h3>'+(b.secrecy?
      flow(chip(b.secrecy.secret?'Место в тайне':'Координаты проданы',b.secrecy.secret?'green':'rose'))+
      numberRow([['В тайне',money(b.secrecy.privateOption)],['С продажей',money(b.secrecy.saleOption)]])+
      '<p class="minor">Условная ценность будущего выхода. После раскрытия места остаётся 18 мед. плюс выручка за копии. До продажи показана цена для обоза. Будущая добыча в кассу не зачисляется.</p>':
      '<p>Нет наблюдения жилы. Сначала доберитесь до берега или примите доклад о нём.</p>'))+
    block('<h3>Последние сделки</h3>'+([...b.bought.map(n=>({t:n.t,name:n.name,cost:-n.paid})),...b.sales.map(n=>({t:n.t,name:n.buyer,cost:n.price}))].sort((a,b)=>b.t-a.t).slice(0,4)
      .map(n=>'<div class="row"><span>'+esc(n.name)+'</span><span class="'+(n.cost>0?'green':'dim')+'">'+(n.cost>0?'+':'')+money(n.cost)+'</span></div>').join('')||'<p class="minor">Сделок пока нет</p>'))
  let body=''
  const locked=!!(b.away||b.run)
  if(ui.bench==='offers'){
    body='<div class="half">'+b.offers.map(o=>card('<div class="row"><b>'+o.name+'</b>'+chip('Имя · '+o.rep,o.rep>76?'green':'')+'</div>'+
      '<p>'+o.title+'</p><small>'+ago(o.days)+' · '+duration(o.seconds)+'</small>'+
      (o.id==='scouts'?'<div class="mb">'+optionsAt(b)+'</div>':'')+
      '<div class="row mt"><span class="gold">'+money(o.price)+'</span>'+
      smallBtn('buy:'+o.id,o.sold?'Получено':o.id==='scouts'?'Заказать':o.price?'Купить':'Запросить',o.sold||locked||b.coins<o.price||(o.id==='scouts'&&b.lost))+'</div>')).join('')+'</div>'
  }
  if(ui.bench==='sale'){
    const q=b.quotes.find(q=>q.n.id===ui.saleId)||b.quotes.at(-1)
    if(!q)body=empty('Пока нет сведений для продажи.')
    else{
      const data=Object.fromEntries([...b.quotes].reverse().map(({n})=>[n.id,subject(n)+' · '+n.source+' · '+facts(n)+' · '+hms(n.at)]))
      const inks=b.offers.find(n=>n.id==='scribe')
      body=section('<h3>Что войдёт в копию</h3>'+field('Выберите только одну запись',select('saleId',data,q.n.id))+
        field('Кто получит лист',select('buyer',Object.fromEntries(CLIENTS.map(n=>[n,n])),ui.buyer))+
        block(paper(q.n,{picked:true})+'<p class="minor mt">Первое основание · '+esc(q.n.root)+'</p>')+
        block(hint(q.n.secret?'Покупатель узнает место жилы.':q.n.foreign?'Перепродажа копии. Первичный автор останется известен.':'В копию попадёт только указанный предмет. Закрытые отметки остаются у вас.',q.n.secret?'rose':''))+
        numberRow([['Плата',money(q.price)],['Выдано копий',q.prior],['Срок продажи','45 с']])+
        (q.duplicate?hint('Этому покупателю уже известен источник.'):q.forged?hint('Печать не прошла проверку.'):
          stack(primary('sell:'+q.n.id,'Продать за '+money(q.price),locked)+
            line('exchange:'+q.n.id,'Обмен через картографа · доплата '+money(Math.max(0,inks.price-q.price)),locked||inks.sold||b.coins<inks.price-q.price)))+
        '<p class="minor mt">При обмене выбранный покупатель оплачивает часть копии восточного хода. Остаток цены листа деньгами не выдаётся.</p>')
    }
  }
  if(ui.bench==='journal'){
    const strangers=b.records.filter(n=>n.foreign)
    const received=strangers.map(n=>{
      const check=b.checks.find(q=>q.id===n.id)
      const count=strangers.filter(q=>q.root===n.root).length
      return paper(n,{summary:true,buttons:'<p class="minor">Основание · '+esc(n.root)+' · копий '+count+'</p>'+
        (check?chip(check.fake?'Подлог':'Источник установлен',check.fake?'rose':'green'):
          smallBtn('verify:'+n.id,'Проверить печать · 2 мед., 120 с',locked||b.coins<2))})
    }).join('')
    body=section('<h3>Полученные листы</h3>'+(received||empty('Нет чужих листов')))+
      section('<h3>Кому что отдали</h3>'+(b.sales.length?grid(['Кому','Что','Основание','Оплата'],b.sales.map(s=>[esc(s.buyer),esc(subject(s.sent)),esc(s.root),s.exchange?'Обмен':money(s.price)])):empty('Копий не выдавали')))
  }
  return columns(header+body,side)
}
function priceReview(){
  const {examples,upper,options,withoutOre:o}=tradeTrials()
  const labels={own:'Своя разведка',skipper:'Лист капитана',broker:'Перекупщик',verified:'Проверка печати'}
  const table=grid(['Условие','Способ','Путь по листу','Всего','Расход','Результат'],
    examples.map(n=>[n.world,labels[n.strategy],duration(n.planned),duration(n.seconds),money(n.coins),n.result]))
  const [a,b]=examples
  popup('Сколько стоит знать заранее','<p>Независимые пробы с одинаковой развилкой. Сравнение не относится к скрытому состоянию текущей карты. Время включает получение сведений и фактически исполненную часть пути.</p>'+
    table+'<h3>Если дорога открыта</h3><p>Чужой замер сберёг '+(a.seconds-b.seconds)+' с при доплате '+money(b.coins-a.coins)+'. Его выгодно брать, если минута в пути стоит дороже '+
    ((b.coins-a.coins)*60/(a.seconds-b.seconds)).toFixed(2).replace('.',',')+' мед. Если случился обвал, передовой спасает отряд от напрасного выхода.</p>'+
    '<h3>Старый верхний план</h3><p>До той же цели на стабильном верхнем ярусе свой дозор с переходом стоит '+money(upper[0].coins)+' и '+duration(upper[0].seconds)+'. Десятилетняя копия архива с переходом стоит '+money(upper[1].coins)+' и '+duration(upper[1].seconds)+'. Оба отряда дошли.</p>'+
    '<h3>Цена тайны</h3><p>Сохранить жилу для следующей вылазки оценивается в 72 мед. Каждая продажа расширяет круг владельцев сведений. После раскрытия остаётся 18 мед. ожидаемой выгоды.</p>'+
    grid(['Кому выдали','Плата','Получено всего','С учётом будущего выхода'],options.map(q=>[q.buyer,money(q.received),money(q.price),money(q.saleOption)]))+
    '<h3>Доход картографа без добычи</h3>'+numberRow([['Доход от копий',money(o.receipts)],['Путь туда и обратно',money(o.outward)],['Осталось',money(o.net),'green']])+
    '<p>Сняли два отрезка до развилки. Первый экземпляр одного замера принёс '+money(o.first)+', второй другому покупателю — '+money(o.second)+'. Повтор тому же покупателю — '+money(o.again)+'. Сбыли и второй отрезок. Весь опыт без добычи.</p>',true)
}
function pausedPanel(b){
  const r=b.run
  return '<div class="eyebrow">Путь прерван</div><h2>'+PAUSES[r.paused]+'</h2>'+
    '<p>Пройдено этапов · '+r.index+' из '+r.target.line.length+'. Начисленное остаётся при смене управления.</p>'+
    numberRow([['Прошло',duration(b.t-r.started)],['Списано',money(r.cash-b.coins)]])+
    block(stack((r.paused==='distance'?primary('resume:accept','Продолжить с новым замером'):'')+
      (r.paused==='carry'?primary('resume:assist','Носильщики · 260 с, 3 мед.',b.coins<(r.target.line.length-r.index)*2+3)+
        (b.cargo?line('resume:drop','Оставить груз · '+(b.wounded?200:50)+' с'):''):'')+
      line('resume:manual','Взять управление')))+block('<p class="minor">Сохраните и откройте лист на этом шаге. В журнале останется одна оплата каждого события.</p>')
}
function passageDesk(b){
  const controls='<div class="eyebrow">Доверие к дороге</div><h2>Кому поручить путь</h2>'+
    field('Условие допуска',select('policy',POLICIES,b.policy))+
    '<p class="minor">Нужен свежий законченный замер без нерешённого спора. Учитывается выбранная запись.</p>'+
    block(field('Обратный груз',select('cargo',{0:'Налегке',16000:'16 кг',32000:'32 кг'},b.cargo))+
      field('Состояние отряда',select('wounded',{0:'Все идут сами',1:'Несём раненого'},Number(b.wounded)))+
      '<p class="minor">Длительность — оценка по листам. На месте возможно прерывание.</p>')+
    block(stack(line('preset:pass','Опыт с купленной картой')+line('preset:returning','Опыт с носилками')+line('guideMenu','Сменить проводника',b.replaced)))
  const list=b.routes.map(p=>{
    return card('<div class="row"><h3>'+esc(p.goal)+'</h3>'+chip(p.reason||'Можно поручить',p.reason?'gold':'green')+'</div>'+
      '<p>'+p.line.map(n=>ROUTES[n.k]).join(' → ')+'</p><p class="minor">'+p.line.map(n=>esc(n.source)).join(' · ')+'</p>'+
      '<div class="row mt"><b>≈ '+p.metres+' м · '+duration(p.seconds)+' · '+money(p.cost)+'</b>'+
      smallBtn('start:'+p.id,'Поручить переход',!!(p.reason||b.run||b.away)||b.coins<p.cost)+'</div>')
  }).join('')
  const receipts=section('<h3>Единый журнал переходов</h3>'+(b.receipts.length?
    grid(['Событие','Сообщение','Время','Расход'],b.receipts.map(r=>[esc(r.id.replace('charts-run-','')),esc(r.message),duration(r.seconds),money(r.coins)])):empty('Пока не было ускоренного перехода.')))
  const proposals=section('<h3>Известные варианты</h3>'+(list||empty('Нет записи до следующей метки. Осмотрите устье или запросите листы.')))
  return columns(bar('Из места «'+esc(b.sight.place.name)+'»','Освоенные маршруты',line('tab:chart','На схему'))+
    (b.run?receipts+proposals:proposals+receipts),
    b.run?pausedPanel(b):b.away?patrolPanel(b):b.lost?lostPanel(b):controls)
}
const DARA_LABELS={unanswered:'Ответа не дали',declined:'Отказались',evacuated:'Успели к форпосту',late_search:'К развилке опоздали',late_evacuation:'Срок выноса истёк в пути',search_stopped:'Поиск остановлен',handoff_requested:'Запрошена смена'}
// A mission diagram of reported links. Nothing here queries the referee.
// The crossing of a line and an alert has no geographical meaning.
function daraSketch(d){
  const pos={short:[385,94,'Старая арка'],oral:[385,30,'Со слов раненого'],relay:[385,155,'Дозорный обход']}
  const paths={short:'M206 94 Q254 87 310 94 T566 94',
    oral:'M206 94 C246 94 245 30 302 30 L460 30 C512 30 518 94 566 94',
    relay:'M206 94 C246 94 245 155 302 155 L460 155 C512 155 518 94 566 94'}
  const line=(d,stroke,dash='')=>'<path d="'+d+'" stroke="'+stroke+'" fill="none" stroke-width="3" stroke-linecap="round" stroke-dasharray="'+dash+'"/>'
  const pin=(x,y,r,c)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="#0c1a21" stroke="'+c+'" stroke-width="2"/>'
  const title=(x,y,name,c)=>'<text x="'+x+'" y="'+y+'" fill="'+c+'" stroke="#0c1a21" stroke-width="6" paint-order="stroke" text-anchor="middle">'+esc(name)+'</text>'
  const strokes=d.plans.map(p=>{
    const [x,y,caption]=pos[p.k],color=p.blocked?CORAL:p.checked?MINT:p.k==='oral'?VIOLET:GOLD
    const text=caption+(p.blocked?' · завал':p.checked?' · проверено':p.k==='short'?' · обвал?':' ?')
    return line(paths[p.k],color,p.checked?'':p.k==='oral'?'2 8':'10 7')+
      title(x,y+5,text,color)
  }).join('')
  const here=d.location===d.event.delivered_at_place?206:566
  return '<div class="row"><small>Полученные сведения · без масштаба</small>'+chip('Сплошная линия · сверено','green')+'</div>'+
    '<div class="sketch"><svg viewBox="0 0 750 186" role="img" aria-label="Сведения о дороге от форпоста до развилки">'+
    line('M24 94 H206',MINT)+title(94,78,'Чистильщики',MINT)+strokes+
    pin(206,94,8,MINT)+title(202,124,'Форпост',PALE)+pin(566,94,8,GOLD)+
    title(651,100,d.teamFound?'Отряд найден':'Развилка',PALE)+pin(here,94,15,MINT)+
    '<circle cx="'+here+'" cy="94" r="4" fill="'+MINT+'"/></svg></div>'
}
function daraDesk(b){
  const d=b.dara,e=d.event,res=d.resolution,help=d.choice
  const title=bar('Возможная история · '+(e.level===8?'VIII':esc(e.level))+' ярус','Просьба Дары',line('contract','Данные события')+line('resetDara','Сначала'))
  const letter=section('<div class="eyebrow">Записка посыльного · '+esc(e.messenger_id)+'</div><h2>«'+esc(e.report)+'»</h2>'+
    '<p>Дара, ваша бывшая наставница, не вернулась к сроку. Последняя отметка · '+(e.last_known_place==='fork-8'?'развилка восьмого яруса':esc(e.last_known_place))+'.</p>'+
    block(numberRow([['Срок возвращения',duration(e.due_at_s)],['Наблюдение',duration(e.observed_at_s)],['Просьба дошла',duration(e.delivered_at_s)]]))+
    '<p class="minor">Секунды от общего начала. К моменту передачи уже прошло '+duration(e.delivered_at_s-e.due_at_s)+' после срока. Окно спасения задаётся отдельно.</p>'+block(daraSketch(d)))
  const papers=section('<h3>Что получено и сохранено</h3>'+d.records.slice().reverse().map(n=>'<div class="entry '+(n.source==='Чистильщики'?'foreign':'')+'"><div class="row"><b>'+esc(n.source)+'</b>'+chip(esc(n.confidence))+'</div>'+
    '<p>'+esc(n.reason)+'</p><small>'+(SEARCH_PATHS[n.k]?esc(SEARCH_PATHS[n.k].name)+' · ':'')+'Наблюдение '+(n.at<0?'за два года до просьбы':duration(n.at))+' · доставка '+(n.received<0?'в прежнем походе':duration(n.received))+'</small></div>').join(''))
  const plans=d.plans.map(p=>card('<div class="row"><h3>'+p.name+'</h3>'+chip(p.blocked?'Завал':p.checked?'Проверено':'Требует проверки',p.blocked?'rose':p.checked?'green':'gold')+'</div>'+
    '<p>'+p.claim+'</p>'+numberRow([...(d.teamFound?[['Вынос',duration(p.seconds)]]:[['Поиск',duration(p.seconds)],['С выносом',duration(p.estimate)]]),['Остаток',duration(p.margin),p.margin<0?'rose':'green']])+
    (help&&!res&&!d.away&&!p.blocked?flow((p.checked||d.teamFound?'':smallBtn('dara:scout:'+p.k,'Дозор · 3 600 с'))+
      line('dara:travel:'+p.k,d.teamFound?'Выносить этим путём':'Искать здесь')):'')
  )).join('')
  const control='<div class="eyebrow">'+(res?'Исход':d.teamFound?'Эвакуация':help?'Розыск':'Решение капитана')+'</div>'+
    '<h2>'+(res?DARA_LABELS[res.outcome]:d.teamFound?'У развилки':'На форпосте')+'</h2>'+
    numberRow([['Сейчас',duration(d.now)],['Осталось',duration(d.deadline-d.now),d.deadline<d.now?'rose':'green']])+
    (res?block('<p>'+esc(d.records.at(-1).reason)+'</p><p class="minor">Событие завершено на '+duration(res.resolved_at_s)+'. Все документы остались в деле.</p>')+block(primary('contract','Сверить решение и исход')):
      !help?block(field('Время на поиск и вынос',select('limit',{14400:'4 часа',21600:'6 часов',25200:'7 часов',36000:'10 часов'},d.deadline-d.now))+
        stack(primary('dara:help','Помочь наставнице')+line('dara:decline','Отказаться')+line('dara:ignore','Оставить без ответа'))):
      d.away?block(hint('Дозор у поворота. Капитан ждёт сообщения.')+(d.away.text?'<p class="green mt">'+esc(d.away.text)+'</p>':'')+
        block(stack(line(ui.lens==='eyes'?'daraBook':'daraEyes',ui.lens==='eyes'?'Глазами капитана':'Взглянуть глазами дозора')+primary('dara:receive','Принять лист · 1 800 с')))):
      block('<p>'+(d.teamFound?'Раненого надо вынести до форпоста. Смена подхода возможна.':'Выберите путь или отправьте дозор. Цена ошибки устного описания в прогноз не входит.')+'</p>')+block(line('dara:cancel',d.teamFound?'Вызвать смену':'Остановить поиск')))+
    block('<p class="minor">Это отдельные часы опыта. Эвакуация вычисляется условно. Время жизни отряда определяется внешней моделью.</p>')
  return columns(title+letter+(res?papers:section('<h3>Оценки капитана</h3>'+plans)+papers),control)
}
