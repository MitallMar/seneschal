import type { State } from './types'
import { book, cash, dice, freeCash, has, lit, meeting, meetLeft, merit, mood, party, person,
  remember, rep, requireThat, spend, stamp, timed } from './core'
import { completed, freePlans } from './forecast'
import { give, work } from './town'
import { reveal } from './maze'
import { leave } from './people'
import { aim } from './settlers'

export interface Answer {
  id:string
  label:string
  impact:string
  cost:number
  visit:boolean
  lock?: (s:State)=>string
  apply:(s:State)=>void
}
export interface Letter {
  id:string
  name:string
  face:number
  begin:number
  due:number
  from:string
  text:string
  show:(s:State)=>boolean
  list:Answer[]
}
const yes=()=>true
function item(id:string,label:string,impact:string,cost:number,visit:boolean,apply:(s:State)=>void,
  lock?:(s:State)=>string):Answer{
  return {id,label,impact,cost,visit,apply,lock}
}
function canSettle(s:State,teach=false){
  const g=party(s,18)
  if(!g||g.members.length<3)return 'Хелва останется без напарника.'
  if(g.agency)return 'Сначала нужно исполнить разовый уговор с «Совами».'
  if(s.bid?.people.includes(18)&&!s.bid.result)return 'Сначала ответьте на предложение с востока.'
  if(teach&&!lit(s,'yard'))return 'Откройте учебный двор.'
  if(teach&&!person(s,18).stake)return 'Бертил хочет сначала внести свои 12 монет. Откройте ему личное дело.'
  return ''
}
function settle(s:State,teach:boolean){
  const g=party(s,18)!
  const why=teach?'«Научить нести щит можно, научить бросать труднее». Бертил берёт учеников.':
    '«По голосу отличу, под каким сводом кричит». Бертил служит при поисковой артели.'
  leave(s,person(s,18),why,'retired')
  if(teach)work(s,'yard',4,0,0)
  else work(s,'office',3)
  rep(s,'locals',3)
  if(g.type==='free')freePlans(s,g.id)
  book(s,'people','story','Хелва проводила Бертила','«Белые совы» продолжают втроём. Проверьте, как изменилась их подготовка.','team.'+g.id)
}
// The last response describes ordinary service if a letter reaches its deadline unanswered.
// Declining a proposal never stalls the calendar.
export const mail:Letter[]=[
 {id:'milen',name:'Двое привели третьего',face:2,begin:0,due:0,from:'У крыльца · Милен',show:yes,
  text:'«Не говорите отцу. На лестнице было сухо, а потом вода поползла вверх…» Милен едва держится на ногах. Перевязку уже сделали. Мать принесла деньги, которые откладывала на крышу.',
  list:[
    item('school','Отправить в школу на лодке','Вернётся к следующей декаде с защитой +1. Из-за течи закроются две койки до ремонта.',13,true,s=>{
      const p=person(s,2)
      p.injured=1;mood(p,12)
      remember(s,p,'За место на лодке заплатили из денег на крышу.')
      timed(s,'blocked',9,2);rep(s,'free',5)
    }),
    item('ward','Принять в своей лечебнице','К следующей декаде будет на ногах. Лечебница +4 опыта, Мелита придёт посмотреть на ваш двор.',0,false,s=>{
      person(s,2).injured=1;work(s,'clinic',4);rep(s,'locals',4)
      remember(s,person(s,2),'Первый пациент у нового очага. Мелита пустила переночевать и отца.')
    },s=>lit(s,'clinic')?'':'Сначала откройте лечебницу.'),
    item('home','Уступить свою комнату','Милен пропустит три декады и вернётся к октябрю. Починка крыши по плану.',0,false,s=>{
      remember(s,person(s,2),'На три декады мне отдали комнату с печкой. В первый же вечер принесли карту.')
      rep(s,'locals',2)
    })
  ]},
 {id:'roof',name:'Тазы на верхнем этаже',face:23,begin:1,due:2,from:'Письмо матери',show:s=>has(s,'milen')==='school',
  text:'«Лодка добралась. Крыша своей очереди не дождалась. Обещанные комнаты заливает, и двум людям негде лечь. После дождя к нам пришёл его отец. Кажется, сам плотник».',
  list:[
    item('fix','Нанять плотника','Две койки снова доступны. Постоялый двор получает 4 опыта.',8,false,s=>{
      timed(s,'blocked',0);work(s,'inn',4,8)
    }),
    item('father','Принять помощь отца','Койки вернутся сразу. Пообещать отцу два выхода Милена до конца октября.',0,true,s=>{
      timed(s,'blocked',0);rep(s,'locals',2)
    }),
    item('wait','Дожидаться сухой недели','Жильё останется сырым до конца октября. Затем за работу удержат 5 монет.',0,false,s=>{rep(s,'locals',-2)})
  ]},
 {id:'stall',name:'Кому держать вторые весы',face:20,begin:1,due:2,from:'У переправы · Ремо',show:yes,
  text:'«Твои люди придут с камнем вечером. У меня серебро в кармане уже утром. Сдай мне место у моста, и не станем спорить, кто кому должен». Купец кладёт на подоконник увесистый кошель.',
  list:[
    item('franchise','Сдать место скупщику','Сейчас +12 и по 2 с каждой партии. Утайка вероятнее на 14 пунктов до зимы.',0,true,s=>{
      cash(s,12,'contract','Аренда у моста');timed(s,'broker',9,14);rep(s,'guild',-4)
    }),
    item('joint','Взять его помощника на службу','Торг +6 опыта. Сверка книг снижает риск утайки на 5 пунктов до зимы.',9,true,s=>{
      work(s,'market',6,9);timed(s,'broker',9,-5);rep(s,'free',3)
    }),
    item('pass','Оставить всё по-старому','Скупщик остаётся на дальнем берегу. Можно отвечать быстрым расчётом.',0,false,()=>{})
  ]},
 {id:'short',name:'Партия без клейма',face:6,begin:1,due:7,from:'Хранитель Годан',show:s=>s.lost>0,
  text:'«Не гляди так. Кое-что портится в дороге. А кое-кому надо расплатиться с хозяином комнаты до барки». В расходной книге и на весах разные числа. Пропажу записали, виновника пока нет.',
  list:[
    item('check','Заказать сверку у заставы','Через декаду две записи покажут причину. Если была продажа, можно вернуть часть денег.',4,true,s=>{
      stamp(s,'investigate');rep(s,'guild',2)
    }),
    item('rule','Развести выдачу и приёмку','Риск недостачи ниже на 10 пунктов до зимы. Наём второго писаря дороже.',10,false,s=>{
      timed(s,'rumors',9,-10);work(s,'office',3)
    }),
    item('ignore','Закрыть как убыль','Сохранить отношения. Недобор останется в книге.',0,false,s=>{rep(s,'free',2)})
  ]},
 {id:'levy',name:'Походная повинность',face:21,begin:3,due:4,from:'Застава · госпожа Нерия',show:yes,
  text:'«Князь собирает обоз. От вас ждут либо серебро, либо два груза на осветительные камни. Хотите служить лекарями — покажите мне, где будут лежать люди».',
  list:[
    item('silver','Внести серебро сейчас','Обязательство закрыто. Доверие владетеля +7.',16,false,s=>{rep(s,'lord',7)}),
    item('load','Отдать часть двух добыч','Нужны два успеха на IV или ниже в октябре. Из каждого возьмут 4 мон. Не успеете — штраф 22.',0,true,()=>{}),
    item('beds','Открыть палату для обоза','На две декады закроются две койки. Лечебница +6 опыта, доверие владетеля +9.',2,true,s=>{
      timed(s,'ward',2,2);work(s,'clinic',6);rep(s,'lord',9)
    },s=>lit(s,'clinic')>=2?'':'Нужна лечебница II.'),
    item('delay','Дождаться сборщика','В конце месяца удержат 20 монет. Владетель запомнит отсрочку.',0,false,s=>{rep(s,'lord',-6)})
  ]},
 {id:'map',name:'Засечка на двери',face:4,begin:3,due:5,from:'Гость с другой стороны горы',show:s=>s.routes[4].reveal,
  text:'«Вот край старой карты. К белому камню можно выйти через мёртвые горны или прямо по воде. Дёшево отдам одну половину. Или обменяю на ваш лист».',
  list:[
    item('leaf','Купить нижнюю половину','Откроет VI ярус, если ещё не виден. Даст свежий лист и две декады без сдвига, но не уберёт неожиданности.',12,true,s=>{
      reveal(s,5,'На листе отмечен проход к Горнам.')
      reveal(s,7,'Дирр продал половину карты.')
      const p=s.routes[7];p.seen=s.t;p.witness='Дирр';p.anchor=s.t+1
      remember(s,person(s,4),'Отдал двору нижнюю половину карты.')
    }),
    item('exchange','Обменять сведения о Сводах','Видны оба хода на V. Оба листа будут свежими. У Сводов становится тесно.',0,true,s=>{
      for(const id of [5,6]){
        reveal(s,id,'Восточный свод.')
        s.routes[id].seen=s.t;s.routes[id].witness='Восточный свод'
      }
      s.routes[4].richness=0
      s.routes[4].traced=s.t
    },s=>s.routes[4].reports?'':'Нужен собственный лист IV.'),
    item('own','Оставить чужие карты','Наши искатели сами откроют ходы при удачном выходе.',0,false,()=>{})
  ]},
 {id:'tihon',name:'Расписка в золе',face:14,begin:2,due:7,from:'Хардек у печи',
  show:s=>{const p=person(s,14);return ['hired','camp'].includes(p.status)&&!p.debt},
  text:'«Камень вытаскивал я. Вы за меня заплатили. Теперь в расчёте. Хочу знать, кому я здесь нужен, когда уже ничего не должен».',
  list:[
    item('share','Дать долю в новом доме','Хардек останется, жилая улица +5 опыта. Заодно поставит перила для походов на III и ниже.',9,true,s=>{
      const p=person(s,14);p.grace=9;p.wait=0;mood(p,18)
      timed(s,'lines',9);work(s,'homes',5,9)
      remember(s,p,'Там, где раньше спал в сенях, поставили свой очаг.')
    }),
    item('equal','Договор на тех же правах','Решит по возвращении. Нужны постой II, настроение 45 и 5 монет на руках.',0,false,s=>{mood(person(s,14),4)}),
    item('free','Вернуть ему расписку','Останется при настроении от 65. При уходе замолвит слово за вас.',0,false,()=>{})
  ]},
 {id:'bert',name:'Щит у порога',face:18,begin:5,due:7,from:'Бертил и Хелва · Белые совы',
  show:s=>{
    const p=person(s,18),g=party(s,18)
    return !!g&&!g.active&&!g.missing&&!p.injured&&aim(s,p).ready
  },
  text:'«Я обещал унести щит к зиме. А сегодня нёс и думал, кому он достанется». Хелва уже отмерила три равных куска верёвки вместо четырёх. «Велите куда его поставить, старшина. Либо до первых льдин ещё сходим вместе».',
  list:[
    item('teach','Повесить щит в учебном дворе','Бертил покинет отряд. У двора +4 опыта. Личные уроки и общие упражнения дают ещё 2 опыта каждому. Первый личный урок за декаду без платы и встречи.',0,false,s=>settle(s,true),s=>canSettle(s,true)),
    item('watch','Поставить Бертила у подъёма','Бертил покинет отряд и усилит поиск на 3. На новых дальних выходах с запасным путём +1 к защите. Гильдейский двор +3 опыта.',9,true,s=>settle(s,false),s=>canSettle(s)),
    item('winter','Завершить осень со своими','Бертил пока останется в строю. Положит щит после ледостава, если выдержит до зимы.',0,false,s=>{remember(s,person(s,18),'Обещал Хелве закончить осень вместе.')})
  ]},
 {id:'winter',name:'Где переждать зиму',face:5,begin:6,due:7,from:'Список семей у паромщика',show:yes,
  text:'С другого берега просят прислать ответ до ледостава. Зимовка у переправы удержит людей. За это же серебро можно взять лишнего писаря на последние недели.',
  list:[
    item('homes','Снять дома у пристани','Четыре постели до конца сезона. Жители +5 доверия. Жилые дворы +5 опыта.',12,true,s=>{
      timed(s,'lodging',4,4);rep(s,'locals',5);work(s,'homes',5)
    }),
    item('clerk','Привезти второго писаря','Начиная с этой декады на одну встречу больше. Гильдейский двор +3 опыта.',9,false,s=>{
      timed(s,'secretary',4);work(s,'office',3)
    }),
    item('coal','Запасти уголь','У хозяина остаются свои деньги. Кузня получает частное дело на 2 опыта.',0,false,s=>{work(s,'forge',2,5)})
  ]},
 {id:'last',name:'Один свободный воз',face:20,begin:7,due:8,from:'Покупатель перед отплытием',show:yes,
  text:'«Пойду налегке — возьму одного из ваших. Пойду с грузом — придётся сбывать то, что мне закажут внизу по реке». Оба предложения в силе до отплытия.',
  list:[
    item('iron','Взять заказ на железо','Ещё 100 к стоимости каждого нового выхода к Колоколу или Горнам. Действует до конца сезона.',6,true,s=>{
      timed(s,'ironprice',2)
    }),
    item('guard','Привезти связного','Два выхода с печатью и добрыми крючьями из привозного комплекта III.',9,false,s=>{
      give(s,'seal',3,2,null,'Зимний обоз');give(s,'rope',3,2,null,'Зимний обоз')
    }),
    item('safe','Оставить воз для поиска','До конца сезона +3 к силе поисковиков. На последнем выходе зимний вынос всё равно платный.',0,false,s=>{timed(s,'search',2,3)})
  ]}
]
export const pending = (s:State)=>s.end?[]:mail.filter(m=>m.begin<=s.t&&m.due>=s.t&&!has(s,m.id)&&m.show(s))
export function locked(s:State,a:Answer){
  return a.lock?.(s)||(a.visit&&!meetLeft(s)?'Нужна личная встреча.':a.cost>freeCash(s)?'Не хватает '+(a.cost-freeCash(s))+' мон.':'')
}
export function reply(s:State,id:string,option:string,auto=false){
  const m=pending(s).find(x=>x.id===id)
  const a=m?.list.find(x=>x.id===option)
  requireThat(m&&a,'Этот вопрос уже закрыт или ещё не возник.')
  const reason=locked(s,a)
  requireThat(!reason,reason)
  if(a.visit)meeting(s)
  spend(s,a.cost,'help',m.name)
  a.apply(s)
  s.replies.push({id,turn:s.t,option,line:a.label})
  if(a.visit)merit(s,2,'letters')
  book(s,'office',auto?'note':'story',m.name+' · '+a.label,a.impact,'letters')
}

export function closeMail(s:State){
  for(const m of pending(s)){
    if(m.due===s.t)reply(s,m.id,m.list[m.list.length-1].id,true)
  }
}
export function lateNews(s:State){
  const first=has(s,'milen'),p=person(s,2)
  if(s.t===1&&first&&first!=='home'){
    const line=first==='school'?'В школе научили держать вторую печать и рассказали о чужом тоне в голосе. Крышу всё ещё надо чинить.':
      'Мелита успела снять жар. Ваш первый пациент остался на месте и готов к походу.'
    book(s,'people','story','Милен вернулся к столу',line,'hero.2')
    remember(s,p,line)
  }
  if(s.t===3&&first==='home'){
    book(s,'people','story','Три декады у печки','Милен переписал все показания о воде. На одном листе уцелел ход к Сводам.','maze.4')
    reveal(s,4,'Милен нашёл запись в старой книге.')
    s.routes[4].seen=s.t;s.routes[4].witness='Милен';work(s,'office',4)
  }
  if(s.stamps.investigate===s.t-1){
    const why=dice(s,'ledger',3,0)
    const titles=['Расколотая пластина','Нашёлся второй покупатель','Свечи на две смены']
    const details=['Второй весовщик нашёл в мешке крошку. При выносе товар разбили. Несправедливого взыскания не было. Доверие искателей +5.',
      'Одну партию продали ниже моста. Вернули недостающие доли. В план +2 и в кассу +3. Старшины попросили не задерживать плату.',
      'Приходный лист верен. Зато приказчик выписал лишние свечи на имя Годана. Вернули 6 монет и передали книгу другому.']
    if(!why)rep(s,'free',5)
    if(why===1){
      s.collected+=2;s.toll+=10;s.lost=Math.max(0,s.lost-50)
      cash(s,3,'take','Найденная партия',50)
    }
    if(why===2)cash(s,6,'service','Возврат по свечам')
    timed(s,'rumors',9,-5)
    book(s,'money','story',titles[why],details[why],'money')
  }
  if(s.t===6&&has(s,'roof')==='wait'){
    timed(s,'blocked',0)
    cash(s,-5,'upkeep','Осенний ремонт кровли')
    book(s,'town','note','Над печью сухо','Две койки снова доступны. Плотнику заплатили 5 монет.','site.inn')
  }
}

export const armyCount = (s:State)=>s.tales.filter(x=>x.turn>=3&&x.turn<=5&&x.route>=4&&completed(x.result)).length
export function reckon(s:State){
  if(has(s,'levy')==='load'&&s.t<6){
    const paid=s.stamps.caravanLoads||0
    const n=Math.min(armyCount(s),2)
    if(n>paid){
      cash(s,-4*(n-paid),'upkeep','Камни в княжеский обоз')
      s.stamps.caravanLoads=n
      book(s,'money','note','В обозе '+n+' из 2 партий','Взяли вашу долю с глубоких поставок за этот месяц.','letters')
    }
    if(s.t===5&&n<2){
      rep(s,'lord',-14);cash(s,-22,'upkeep','Неустойка за походный сбор')
      book(s,'office','down','Не пришли камни','Возы ушли пустыми. Штраф 22 монеты. Доверие владетеля −14.','money')
    }
    if(s.t===5&&n===2){
      rep(s,'lord',11);merit(s,3,'letters')
      book(s,'office','up','Застава навьючила обоз','Вы держите слово. Доверие владетеля +11.','charter')
    }
  }
  if(s.t===5&&has(s,'levy')==='delay'){
    cash(s,-20,'upkeep','Сборщик забрал серебро')
    book(s,'money','down','Роспись сборщика','После отсрочки удержано 20 монет.','money')
  }
  if(s.t===5&&has(s,'roof')==='father'){
    const p=person(s,2)
    if(p.tours>=2){
      work(s,'homes',6,7)
      rep(s,'locals',8);merit(s,2,'letters')
      book(s,'town','up','Плотник привёл семью','Милен ходил за своей долей, как условились. Жилые дворы +6 опыта.','site.homes')
    }else{
      rep(s,'locals',-9);mood(p,-15)
      book(s,'people','down','У ворот ждал отец','Обещаны два возвращения Милена. Обещание не сдержали. Жители −9, настроение Милена −15.','hero.2')
    }
  }
  const t=person(s,14)
  const promise=has(s,'tihon')
  if(promise&&promise!=='share'&&s.stamps.tikhonDone==null){
    const g=party(s,14)
    if(!['hired','camp'].includes(t.status)||g?.active||g?.missing)return
    stamp(s,'tikhonDone')
    const stays=promise==='equal'?t.mood>=45&&lit(s,'inn')>=2&&t.money>=5:t.mood>=65
    if(stays){
      t.grace=9
      rep(s,'free',5);merit(s,3,'letters')
      remember(s,t,'Свободен. Решил перезимовать в стане.')
      book(s,'people','up','Утром Хардек снова у весов','«Долгов нет. Выходит, теперь я сам привёл себя наниматься». Доверие искателей +5.','hero.14')
    }else{
      leave(s,t,'Вольный человек ушёл брать работу на обозе.')
      if(promise==='free'){rep(s,'free',9);book(s,'people','story','Весть с того берега','Хардек рассказал про двор. Порекомендовал вас вольным.','repute')}
    }
  }
}
