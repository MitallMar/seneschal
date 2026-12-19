const historyMemo=new Map()
function readHistory(options){
  const {map,span,count,seed,drift}=options
  const key=[map,span,count,seed,drift].join('/')
  if(!historyMemo.has(key)){
    if(historyMemo.size>=6)historyMemo.delete(historyMemo.keys().next().value)
    historyMemo.set(key,eraPolicies({map,span,count,seed,drift}))
  }
  return historyMemo.get(key)
}
function graph(series,year){
  const x=y=>54+(y-1)*718/(series.length-1)
  const y=p=>210-1.85*p
  let paths=''
  for(const a of [0,25,50,75,100]){
    paths+='<line x1="54" y1="'+y(a)+'" x2="772" y2="'+y(a)+'" stroke="#394a50"/><text x="4" y="'+(5+y(a))+'">'+a+'%</text>'
  }
  for(const n of series)if(n.year===1||n.year%5===0)
    paths+='<text x="'+x(n.year)+'" y="235" text-anchor="middle">'+n.year+'</text>'
  paths+='<path d="M'+x(year)+' 13 V212" stroke="#e9ddbe" stroke-dasharray="4 5"/>'
  for(const [k,col] of [['accessible',VIOLET],['correct',MINT],['fresh',GOLD]]){
    paths+='<polyline stroke="'+col+'" fill="none" stroke-width="2.8" points="'+series.map(n=>x(n.year)+','+y(n[k])).join(' ')+'"/>'
    paths+='<circle cx="'+x(year)+'" cy="'+y(series[year-1][k])+'" r="5" fill="'+col+'"/>'
  }
  return '<svg class="plot" viewBox="0 0 803 248" role="img" aria-label="Доступные, верные и свежие сведения по годам">'+paths+'</svg>'
}
function historyDesk(){
  const o=ui.history,data=readHistory(o),chosen=data.find(p=>p.policy===o.policy)
  const m=chosen.metrics,current=chosen.periods[o.year-1]
  const percent=n=>n+'%'
  const options=flow(select('hist.map',MAPS,o.map,'Карта')+select('hist.seed',{3417:'Зерно 3417',1847:'Зерно 1847',7049:'Зерно 7049'},o.seed,'Зерно')+
    select('hist.count',{24:'24 отряда',36:'36 отрядов',60:'60 отрядов'},o.count,'Отряды')+
    select('hist.span',{20:'20 лет',35:'35 лет',50:'50 лет'},o.span,'Лет')+select('hist.drift',{0:'Заморозить сдвиги',1:'По поясам',2:'Частые сдвиги'},o.drift,'Сдвиги'))
  const header=bar('Отдельное испытание · четыре сезона за год','Как расходятся сведения',line('historyHelp','Как считать'))+options
  const plot=section('<div class="row"><h3>На исходе '+o.year+'-го года</h3>'+chip(POLICIES_YEARS[o.policy],'gold')+'</div>'+
    numberRow([['Можно достать',percent(current.accessible),'violet'],['Совпадают с миром',percent(current.correct),'green'],['Свежие по дате',percent(current.fresh),'gold']])+
    graph(chosen.periods,o.year)+
    '<label><span class="minor">Год '+o.year+' из '+o.span+'</span><input id="year" type="range" min="1" max="'+o.span+'" value="'+o.year+'" aria-label="Год наблюдения"></label>'+
    numberRow([['Разведок за год',current.surveys],['Повторов',current.routine],['Исправлений',current.corrections],['Сделок',current.trades],['Потеряли путь',current.lost]])+
    '<p class="minor">Доля всех пар «отряд и ход» на конец года. Сведения могут оказаться верными и после расчётного срока.</p>')
  const comparison=section('<h3>Одинаковые события и запросы за '+o.span+' лет</h3>'+grid(['Правило','Доступ','Разведки','Повторы','Ошибки','Сбились','Выручка, мед.','Выигрыш, ч'],data.map(q=>[
    toggle('history:'+q.policy,POLICIES_YEARS[q.policy],o.policy===q.policy,'tiny line'),percent(q.final.accessible),q.metrics.surveys,q.metrics.routine,q.metrics.wrong,q.metrics.lost,q.metrics.revenue,
    Math.round((q.metrics.visits*380-q.metrics.surveys*380-q.metrics.lost*600)/3600)
  ]))+'<p class="minor mt">Часы сравниваются с осмотром перед каждым запросом. Стоимость общей съёмки тоже вычтена. Выручка переходит между отрядами.</p>')
  const stats=section('<h3>Что осталось у отрядов</h3><div class="scroll">'+grid(['Отряд','Листов','Доступ','Свежих','Верных','Унаследовано','Продано','Выручка','Потрачено на копии','Итог, мед.'],chosen.distribution.map(t=>[t.id+1,t.papers,t.access+' / '+chosen.topics,t.fresh,t.matching,t.inherit,t.sold,t.received,t.paid,t.profit]))+'</div>')
  const story=chosen.story.filter(q=>q.year<=o.year)
  const timeline=story.map(n=>'<div class="logrow"><small>'+n.year+' г. · д. '+((n.day-1)%365+1)+(n.team?' · №'+n.team:'')+'</small><span>'+esc(n.reason)+(n.paper?'<small class="detail">Лист '+n.paper+' · отряд '+n.source+(n.claim?' · открыт':' · закрыт')+'</small>':'')+'</span></div>').join('')
  const side='<div class="eyebrow">История открытия</div><h2>Западный ход</h2><p>Глубина · '+esc(MAPS[o.map])+'. Контрольный ход впервые снимает отряд №1.</p>'+
    block('<div class="scroll">'+(timeline||empty('До открытия'))+'</div>')+
    block('<h3>За весь срок</h3>'+numberRow([['Ушли',m.departures-m.deaths],['Погибли',m.deaths],['Утеряно листов',m.forgotten]])+
    numberRow([['Унаследовано',m.inherited],['Листов создано',chosen.final.records],['КиБ данных',Math.round(chosen.final.bytes/1024)]])+
    '<p class="minor">Без учёта интерфейса и вспомогательных индексов. Пиковое потребление памяти измерено отдельно в испытаниях.</p>')
  return columns(header+plot+comparison+stats,side)
}
function historyHelp(){
  popup('Летопись знаний','<p>Это опыт с самостоятельными отрядами. Его участники получают одинаковые по зерну запросы и смены проводников. Сведения идут в личные листы, общую библиотеку или на продажу.</p>'+
    '<h3>Что меняют правила</h3><p>«Секреты» оставляют копии у проводника. «Общие отчёты» открывают их всем. При торговле гильдии передают замеры прямого спуска и перешейка, остальные можно продать. Наследники сохраняют часть личных записей. В двух последних пробах каждая дорога снимается за счёт отрядов в начале каждого сезона. Для читателя копии бесплатны. В последней пробе ошибки замера исключены.</p>'+
    '<h3>Как читать числа</h3><p>Повтором считается новая съёмка уже известного отряду или гильдии хода при совпадении с нынешним состоянием и возрасте до года. Исправление засчитывается, когда неверную запись удалось заменить верной. Если группа рассчитывала на проход и заблудилась, она теряет 600 секунд и 8 медяков. Осмотр стоит 380 секунд и 4 медяка. Копия стоит 3 медяка.</p>'+
    '<p>Доступ включает личные и общие листы и предложения продавцов. При совпадении даты вначале учитывается своя копия. Итог отряда учитывает оплату своих осмотров, покупки, продажи и потери. Отдельной выручки за добычу здесь нет. Часы и доступность оценивают все отряды вместе. Параметры служат для сравнения правил.</p>')
}
