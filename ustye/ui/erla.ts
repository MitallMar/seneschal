import type { Counsel } from '../sim/advice'
import { atTable, exampleTrips } from '../sim/advice'
import { canPlan } from '../sim/routes'
import { d10, effect, gear, has, shortDate } from '../sim/core'
import { modes } from '../sim/data'
import { siteName } from '../sim/maze'
import { costLeft, plots } from '../sim/plots'
import { places } from '../sim/shops'
import { B, I, chip, face, metric, modal, note, optionsOf, pct, small, split, sub } from './common'
import { routes, run, s, ui } from './state'

const coins=(x:number)=>String(Math.round(x*10)/10).replace('.',',')
const quote=(line:string)=>'<p class="erla-quote">«'+line+'»</p>'
function lead(action:string,title:string,line:string,id=-1,icon='quill'){
  return B(action,(id<0?I(icon,23):face(id,38))+'<span class="grow"><b>'+title+'</b><small>'+line+'</small></span>'+I('chevron',15),'rowbtn erla-link')
}
function answer(x:Counsel){
  const concern=x.concern
  const w=x.worrisome
  switch(w){
  case 'rescue':{
    const g=x.lost!,r=x.search!
    const name=s.names[g.missing!.patient]
    return quote('У ворот у всех одна весть. Из тех, кто не вышел, в худшем состоянии '+name+'. Сейчас решается, кого мы увидим за этим столом.')+
      lead('team:'+g.id,'«'+g.name+'» · поиск '+r.value+' из '+r.need,
        (r.deficit>0?'Не хватает '+r.deficit+'. ':'Нужная сила есть. ')+(g.missing!.extra?'Помощь уже в пути.':'Местные дают ещё 4, чистильщики с лекарем 10.'),g.missing!.patient)
  }
  case 'supplies':return quote('Кому же мы обещали столько припасов? В лавке в долг не дают. Пока не сойдётся счёт, за ворота никого не выпустят.')+
    lead('go:money','Не хватает '+-x.figures.free+' монет','Проверить залог, аванс и расходы. Можно сменить цель дальнего выхода.',-1,'cash')
  case 'message':{
    const g=x.returning!,a=g.active!
    return quote(a.find?'Посыльный ноги стёр. Давай послушаем, что они нашли. Продать можно сразу, а если дать образец здешнему мастеру, от него толк будет и после.':
      'Проводник просит сверить карту. Говорит, пока были внизу, ход изменился. Если пошлёшь кого вдогонку, второго уже не успеем.')+
      lead('plan:'+g.id,g.name+' · '+siteName(a.route),'Вернутся к '+shortDate(a.due)+'. Посмотреть донесение и варианты помощи.',a.lead)
  }
  case 'signature':return quote('Вольные, может, и рады у нас зимовать. А кто на бумаге останется? Без подписей нам этот дом не отдадут.')+
    lead('go:teams','Нужен договор с отрядом','Заключить договор с вольными или собрать своих из двух и более человек.',-1,'group')
  case 'winter':return quote('Я ключ всё утро в кармане верчу. Завтра его либо тебе отдам, либо откупщику. Пересчитаем ещё разок?')+accounts(x,false)
  case 'word':return quote('Знаешь, чем твои слова дороже моих? Твои записывают. Проверь, пойдёт ли с отрядом тот, кому обещано.')+
    lead('open:vow.'+x.vow!.who,s.names[x.vow!.who]+' ждёт ответа делом','Проверить условия до '+shortDate(x.vow!.due)+'.',x.vow!.who)
  case 'competition':return quote('С востока снова за людьми прислали. А я думаю, что у человека здесь останется, если уедет. Порой свой угол важнее жалованья.')+
    lead('open:rival','Предложение из соседнего двора',s.names[x.rival!.id]+' · решится к '+shortDate(x.rival!.due)+'.',x.rival!.id)
  case 'mail':{
    const m=x.mail
    return quote(m.id==='milen'?'Милен на ногах не стоит. В столице его быстро поднимут, только чем я крышу покрою? Лечебница под боком всем бы пригодилась. А отдадим ему твою комнату — до октября со двора не выйдет.':
      m.id==='roof'?'Сегодня ночью три раза тазы меняла. Отец Милена обещает всё починить, но ты сначала узнай, о чём он попросит взамен.':
      m.id==='stall'?'Кто к нам с добычей, кто к Ремо. Он платит сразу. Сходим к весам, послушаем, что предложит?':
      'Я письма на столе по сроку разложила. Если отложишь до барки, там сами решат, как поступить.')+
      lead('open:letter.'+m.id,m.name+' · до '+shortDate(m.due),'Без ответа · '+m.list.at(-1)!.label.toLowerCase()+'.',m.face)+
      (m.id==='milen'?note('Перо возле ответа означает, что вам понадобится личная встреча. К Эрле можно вернуться со страницы стана.'): '')
  }
  case 'refused':return quote('Один из старших от меня глаза отводит. Если упрётся, люди останутся греть лавку. Погляди, чего им недостаёт.')+
    lead('plan:'+x.refuse!.g.id,x.refuse!.g.name+' · выход под вопросом',x.refuse!.view.stop,x.refuse!.g.lead)
  case 'leave':return quote('Тот, кто шёл к нам за первой работой, теперь сам может выбирать, на кого работать. Посмотри, что его держит здесь.')+
    lead('open:hero.'+concern!.p.id,s.names[concern!.p.id]+' · терпения на '+concern!.asks.left+' дек.',concern!.asks.asks.join(' · '),concern!.p.id)
  case 'shared':{
    const y=x.overlap!,q=y.view.job.quote
    return quote('Вчера всем хватало, а сегодня у одной жилы два хозяина. У нас с соседкой так с яблоней было. Каждой досталось по полкорзины.')+
      lead('open:destinations.'+y.g.id+'.'+y.g.order,siteName(y.g.route)+' · '+y.g.name,
        'Там же · '+y.view.rivals.join(', ')+'. До встречи '+q.claim+(q.claim!==q.alone?' вместо '+q.alone:' после округления')+'. Сравнить места.',y.g.lead)
  }
  case 'danger':{
    const y=x.bold!
    return quote('Знаешь, на что люди глядят, когда приходят к нам наниматься? Сколько пустых кружек я убираю со стола. Подумай, стоит ли так рисковать.')+
      lead('plan:'+y.g.id,y.g.name+' · '+siteName(y.view.job.route),'Травма или пропажа · '+pct(y.view.injured)+'. '+(y.g.active?'Проверить возвращение.':'Сверить снаряжение и путь.'),y.g.lead)
  }
  case 'shelf':{
    const g=x.canEquip
    if(!g)return directions(x)
    return quote(x.opening==='school'?'Милен на лодке, деньги на крышу там же. На остальных пока не траться. За дверью полка с добрыми вещами.':
      x.opening==='ward'?'Наконец-то у нас свой лекарь. Утром ему будет полегче. Я пока с полки пыль смела, выдай ребятам что-нибудь в дорогу.':
      'Постелю ему у печи, а ты погляди на полку у двери. Вещи там уже оплачены. Жалко тратить их на пустяк.')+
      lead('stock:'+g.id,'Оснастить «'+g.name+'»','Выдано '+gear(s,g).length+' из 3. До печати вещи можно вернуть в кладовую.',-1,'bag')
  }
  case 'lesson':return quote('Вольные сами выберут, куда идти. Своим можно велеть разведать дорогу. С новой картой легче будет всем, только тюков принесут поменьше.')+directions(x)
  case 'cash':return quote('Загляни-ка в сундук. Что из этих денег уже обещано другим? Рассчитаемся, а там решим, на что хватит.')+accounts(x,false)
  case 'land':return quote(s.deed?'Они уже колья вбили, теперь ждут серебра. Если кто из наших поможет, выйдет дешевле. Смотри только, срок не упусти.':
    'Землемер из ставки пришёл. Говорит, с одного двора города не бывает. Выбери, кому отдать полосу за рекой. Осенью можно взяться только за одно дело.')+
    lead('open:plot',s.deed?plots[s.deed.plot].title+' · осталось '+costLeft(s,s.deed.plot)+' мон.':'Пристань, улица или дозор',
      'Разметка до конца октября. Рассчитаться с артелью нужно до 10 ноября включительно.',-1,'town')
  case 'rank':return quote('Ты у меня с детства учишься на ходу. Чему на этот раз хочешь научиться?')+
    lead('open:master','Есть очки навыков · '+s.master.points,'Улучшить чтение карт, уговор или снабжение. Это не займёт встречи.',s.start.portrait)
  case 'graduate':return quote('Мастера к тебе с утра ходили. Работы переделали на целую ступень, теперь бы решить, чему учиться дальше.')+
    lead('open:site.'+x.graduate,places[x.graduate!].n,'Выбрать одно направление для заведения.',-1,'tools')
  case 'contract':return quote('За один и тот же выход можно и на торгу выручить, и от гильдии получить. Только задание надо взять вовремя.')+
    lead('go:contracts','Подряд на месяц','Подписать один подряд до '+shortDate(s.t+1-s.t%3)+'. Проверить награду и срок.',-1,'scroll')
  case 'pace':return quote(x.remainder?'Мешки у весов я и сама сосчитаю. Скажи лучше, сколько ещё нужно привезти до конца месяца?':
    'Ну что, за этот месяц мы в срок. Может, кому дать передохнуть? К зиме здоровые руки понадобятся.')+accounts(x,false)
  }
}
function directions(x:Counsel){
  const list=canPlan(s)
  const g=list.find(y=>y.id===ui.selected)||list.find(y=>y.type==='house')||list[0]
  if(!g)return note('Сейчас всем уже дали дорогу или кого-то ждут. В «Отрядах» можно проверить, кому ещё успеет помочь гонец.')+small('go:teams','К отрядам')
  return sub('Куда пойдут «'+g.name+'»',chip('Все вместе ≈ '+coins(x.figures.likely/25)))+
    exampleTrips(s,g).map(y=>{
      const v=y.view
      const signed=g.route===y.route&&g.order===y.order
      const info=v.stop||('Успех '+pct(v.clear)+' · срыв '+pct(v.injured)+(v.rivals.length?' · делят жилу':'')+
        (y.charge?' · премия '+y.charge:'')+(y.due?'':' · ждём '+shortDate(v.job.due)))
      return B('consider:'+g.id+'.'+y.route+'.'+y.order,
        '<span class="grow"><b>'+siteName(y.route)+' · '+modes[y.order].name+'</b> '+(signed?chip('Назначено','ok'):'')+
        '<small>'+info+'</small></span><b>≈ '+coins(y.total)+'</b>'+I('chevron',15),'rowbtn erla-link')
    }).join('')+
    note('Справа средний взнос всех отрядов к '+shortDate(s.t)+'. Откройте строку для примерки. Назначение подтверждается на карте.')+
    split(small('open:destinations.'+g.id,'Все направления'),small('stock:'+g.id,'Кладовая'))
}
function accounts(x:Counsel,full=true){
  const f=x.figures
  const difference=Math.max(0,x.remainder-f.high/25)
  const pace=x.remainder?'До '+x.close+' нужно ещё '+x.remainder+'. Это товар на '+x.remainder*25+'.':
    'План месяца уже выполнен.'
  const line=difference>0&&s.t%3===2?'Даже при лучшем исходе не хватает '+difference+'. '+
    (s.t===8?'Проверьте другие назначения.':'Срок сорвётся, но отставание можно нагнать.'):pace
  return '<div class="metrics tight erla-count">'+metric('Свободно',x.free)+metric('Расходы',x.regular)+
    metric('С весов',coins(f.likely*.06))+metric('В план',coins(f.likely/25))+'</div>'+
    lead('open:receipts','К '+shortDate(s.t)+' в план от '+f.low/25+' до '+f.high/25,line,-1,'cash')+
    (full?note('Суммы с весов и в план средние, с учётом риска. В расходах содержание, припасы и проверка. Особые события, торг и расчёт по долгам учтут отдельно.')+
      lead('go:money','Долг · '+s.debt,'К зиме нужно внести ещё '+x.threshold+' с добычи. Деньги из кассы пойдут на долг после последней барки.',-1,'coin'):'')
}
function household(x:Counsel){
  const opening=x.opening
  const boy=x.patient
  const concern=x.concern
  const name=s.names[2]
  const roof=has(s,'roof')
  const history=boy.status==='dead'?'К отцу его на днях зайду. Сколько раз хотела, не решалась.':
    boy.status==='left'?'Милен теперь в других краях. Когда-нибудь всё равно заедет.':
    opening==='school'?(effect(s,'blocked')?'Милен к нам вернулся из столицы, а из-за крыши у меня две постели пустуют.':
    roof==='father'?'Отец Милена, помню, крышу нам спас. Этого я не забуду.':'Вспоминаю ту лодку с Миленом. Хорошо, что мы тогда нашли деньги.'):
    opening==='ward'?'Первой записью в лечебной книге значится Милен. А теперь приглядись, сколько ещё людей в этом дворе.':
    opening==='home'&&boy.injured?'В твоей комнате тепло. Я оставила у изголовья чернила, пусть заносит на лист всё, что запомнил.':
    'Здесь, за обедом, человек проговаривается, что ему нужно. А у тебя на службе он промолчит до самой последней недели.'
  const story=s.t===0?'Мы и хлеб с тобой надвое делили. А теперь целый двор. Пусть каждый знает, где ему постелют.':history
  return quote(story)+
    lead('open:site.homes',x.rooms<0?'Не хватает мест · '+-x.rooms:'Свободных мест · '+x.rooms,
      'Живут у нас · '+x.people+'. Запросы растут с уровнем. Медлить с жильём особенно опасно.',-1,'bed')+
    (concern?lead('open:hero.'+concern.p.id,s.names[concern.p.id]+' считает дни',concern.asks.asks.join(' · '),concern.p.id):
      lead('open:hero.2',name+' · личное дело','Привычки, здоровье, прошлые выходы, деньги и планы.',2))+
    (x.vow?lead('open:vow.'+x.vow.who,'Слово старшины · '+s.names[x.vow.who],'Проверить условия обещания.',x.vow.who):
      lead('open:neighbors','Кто пускает корни','Узнать, чего ждут от двора и кто готов вложить в него свои деньги.',-1,'home'))
}
const captions=['На сегодня','Выходы','Деньги','Люди']
export function erla(tab=0){
  if(!Number.isInteger(tab)||!captions[tab])tab=0
  const x=atTable(s,routes)
  const page=tab===0?answer(x):
    tab===1?quote('На карте пальцем вести легко. Глянь, сколько обещают поднять все вместе. Если к одной жиле прибежит полдвора, каждый принесёт поменьше.')+directions(x):
    tab===2?quote('С каждой сотни, что люди сдают на весах, шесть монет наши. Ещё четыре пиши в счёт грамоты. Гильдия считает только добычу. Своим серебром недостачу не покроешь.')+accounts(x):
    household(x)
  const panel=Math.min(2,Math.floor(s.t/3))
  const last=run.turns.length-1
  return modal('Семейный двор · '+d10(s.t),'За столом с Эрлой',
    `${B('open:from.23',face(23,78)+'<span><b>Эрла</b><small>'+['Мать · двор у брода','Мать · время большой воды','Мать · перед ледоставом'][panel]+'</small></span>'+I('chevron',17),'erla-art erla-month-'+panel,'Откуда родом Эрла')}
    ${optionsOf(captions.map((t,i)=>['replace:erla.'+i,t]),'replace:erla.'+tab,'erla-tabs')}
    <div class="erla-body">${page}</div>
    ${tab===0?split('<small>Разговор с матерью бесплатный</small>',small('open:meetings','Встреч осталось · '+x.meetings)) :''}`,
    (last<0?small('open:guide','Как играть'):small('open:outcome.'+last,'Что изменилось'))+
    (run.draft.length?small('open:changes','Сравнить с утром'):'')+
    B('review','Сверить назначения '+I('arrow',15),'btn primary'),'medium')
}
