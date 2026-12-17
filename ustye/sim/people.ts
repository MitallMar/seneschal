import type { Axis, Order, Person, State, Team, Tenure } from './types'
import { byOwner, openHouse, activity } from './homes'
import { pocket } from './wallets'
import { folk, levels, roster, skills } from './data'
import { restAtHome } from './strain'
import { landRank } from './plots'
import { teamwork } from './links'
import { improveCrew } from './crews'
import { places } from './shops'
import { activeFolk, book, cash, did, has, idle, lit, meeting, merit, mood, onBooks, party,
  peak, person, practice, remember, rep, requireThat, spec, spend, stamp, team, teamLink, workers } from './core'
import { headcount, returnKit, roomCount, shortage, work } from './town'

export const memberLink = (id:number)=>'hero.'+id
export const secondNames=['Ветры','Ольхи','Берестяные','Первый снег','Свой круг','Перевал','Волчья ягода','Ступени','Свеча']
export function squad(id:number,name:string,type:Tenure,members:number[],route:number,t=0):Team{
  return {id,name,type,members,lead:members[0],route,order:'work',via:-1,backup:false,repeat:true,progress:0,fame:0,joint:{},tactic:'',failures:0,pay:0,
    gross:0,visits:[],joined:t,agency:0,
    active:null,missing:null,gone:''}
}
export function growPeople():Person[]{
  return roster.map(d=>{
    const hired=[0,1,2,3,5,10].includes(d.id)
    const available=d.id>=24?99:({4:3,11:1,12:0,13:2,14:0} as Record<number,number>)[d.id]??4
    return {id:d.id,level:d.rank,xp:0,skill:[...d.skill],focus:d.focus,power:d.power,craft:d.kit,
      condition:5,character:d.base,injured:d.id===2?3:0,hurt:d.id===2?1:0,pull:0,fatigue:0,
      mood:d.id===14?46:60,wait:0,tours:0,highest:0,money:d.rank*3,title:'',memory:[],
      status:hired?'hired':available===0?'loose':'away',available:hired?-1:available,debt:d.id===14?3:0,
      training:0,grace:hired?1:-1}
  })
}
export const nextRank = (p:Person)=>7+3*p.level
export const lureLimit = (s:State)=>8+(peak(s,'bath',2)?2:0)
export const bertTeaches = (s:State)=>has(s,'bert')==='teach'&&!did(s,'bertLesson')
export const lessonPrice = (s:State)=>bertTeaches(s)?0:lit(s,'yard')?3:7
export const lessonGain = (s:State)=>4+lit(s,'yard')+(spec(s,'yard',2)?2:0)+(has(s,'bert')==='teach'?2:0)
export function patience(s:State,p:Person){
  const help=[
    s.master.word>=2?'уговор старшины':'',spec(s,'homes',2)?'жилые дворы':'',
    p.mood>=80?'хорошее настроение':'',p.stake?'личный вклад':'',landRank(s,'street')>=2?'новая улица':''
  ].filter(Boolean)
  const base=p.level>=4?2:p.level>=3?3:4
  const own=!!byOwner(s,p.id)
  const extra=Math.min(help.length,2)+Number(own)
  if(own)help.push('свой дом')
  return {help,base,extra,limit:base+extra}
}
export const waitLimit = (s:State,p:Person)=>patience(s,p).limit
export function train(s:State,p:Person,xp:number,topic=''){
  if(p.level>=8||xp<=0)return
  p.xp+=xp
  while(p.level<8&&p.xp>=nextRank(p)){
    p.xp-=nextRank(p)
    p.level++
    p.skill[p.focus]++
    if(p.level%2===0)p.power++
    const line=skills[p.focus]+' +1'+(p.level%2===0?', сила +1':'')+(topic?'. '+topic:'')
    if(p.level===8)p.xp=0
    p.title=['','Подручный','Ходок','Ветеран','Старший ходок','Знаток','Мастер','Ведущий','Легенда'][p.level]
    remember(s,p,'Ступень '+p.level+'. '+line)
    if(!p.wait)p.grace=Math.max(p.grace,s.t)
    book(s,'people','up',s.names[p.id]+' · уровень '+p.level,line+'. Запросы к городу выросли.',memberLink(p.id))
    merit(s,1,'train')
  }
}
export function options(s:State,p:Person){
  const id=p.hurt>0&&p.id===3?'clinic':folk(p.id).drive
  const rank=Math.min(4,Math.max(0,p.level-1))
  const need=rank>lit(s,id)
  const asks=need?[places[id].n+' '+levels[rank]+' (есть '+levels[lit(s,id)]+')']:[]
  if(shortage(s))asks.push('Тёплый постой для всех')
  if(p.level>2&&p.tours>1&&p.money<4)asks.push('Хотя бы 4 мон. на руках')
  if(p.mood<29)asks.push('Отношение к двору хотя бы 29')
  if(p.id===4&&p.training>1&&!p.tours)asks.push('Работа в глубине')
  const limit=waitLimit(s,p)
  const offer=s.bid?.people.includes(p.id)&&!s.bid.result?s.bid.due:-1
  return {id,rank,need,asks,limit,left:Math.max(0,limit-p.wait),grace:Math.max(0,Math.max(p.grace,offer)-s.t+1)}
}

export const hireCost = (s:State,id:number)=>Math.max(1,folk(id).cost-3*s.master.word-(peak(s,'inn')?5:0))
export const needRep = (s:State,id:number)=>Math.max(0,folk(id).trust-(s.master.word>=3?5:0))
export const byPost=[24,25,26,27]
export const invitationLimit=(s:State)=>(lit(s,'office')>=4?2:1)+Number(s.bid?.result==='recommend')
export const sent=(s:State)=>byPost.filter(id=>person(s,id).available<90)
export const postage=(s:State)=>Math.max(3,7-s.master.word)
export function postTest(s:State,id:number){
  const who=person(s,id)
  if(!byPost.includes(id)||who.status!=='away'||who.available<90)return 'Приглашение уже использовано.'
  if(s.t>=8||s.end)return 'Не успеют к последней барке.'
  if(sent(s).length>=invitationLimit(s))return lit(s,'office')<4?'Второе приглашение доступно со двором IV.':'Все приглашения отправлены.'
  if(did(s,'courier'))return 'Подвода ушла. Дождитесь следующей.'
  const site=folk(id).drive
  const n=initialNeed(id)
  if(lit(s,site)<n)return 'Нужно открыть · '+places[site].n+' '+levels[n]+'.'
  if(s.trust.free<needRep(s,id))return 'Доверие искателей '+needRep(s,id)+'.'
  return ''
}
export const initialNeed=(id:number)=>Math.max(1,folk(id).rank-1)
export function invite(s:State,id:number){
  const issue=postTest(s,id)
  requireThat(!issue,issue)
  const p=person(s,id)
  spend(s,postage(s),'contract','Гонец · '+s.names[id])
  stamp(s,'courier')
  p.available=s.t+1
  remember(s,p,'Тёплый лист с печатью гильдии. Через десять дней буду в стане.')
  book(s,'people','story','За приглашением · '+s.names[id],'Искателя ждут у ворот через декаду. Договор оплачивается отдельно.','gate')
}
export function enlist(s:State,id:number){
  const p=person(s,id)
  requireThat(p?.status==='loose','Этого человека сейчас нет среди соискателей.')
  requireThat(id<16||byPost.includes(id),'Эти люди пришли вместе. Договаривайтесь со старшей.')
  requireThat(s.trust.free>=needRep(s,id),'Пока не доверяет двору. Нужно доверие искателей '+needRep(s,id)+'.')
  requireThat(headcount(s)<roomCount(s)+2,'Люди уже живут в палатках. Освободите постой.')
  if(!did(s,'intake')||did(s,'second')){
    meeting(s); stamp(s,'intake')
    // An intake meeting covers two applicants, even when separate screens are used.
    s.stamps.second=-1
  }else stamp(s,'second')
  spend(s,hireCost(s,id),'contract','Наём · '+s.names[id])
  p.status='camp'
  p.grace=s.t+1
  pocket(s,p,Math.floor(hireCost(s,id)/2),'sign')
  merit(s,2,'recruit')
  remember(s,p,'Подписан договор с новым двором.')
  book(s,'people','up',s.names[id]+' в резерве','Можно собрать новую связку или усилить действующую.',memberLink(id))
}
export function move(s:State,id:number,to:number){
  const p=person(s,id),g=party(s,id)
  const dst=to<0?undefined:team(s,to)
  requireThat(p&&['camp','hired'].includes(p.status),'Можно назначить только своих людей.')
  requireThat(!g||idle(g)&&g.type==='house','Состав меняют только у своих во дворе.')
  requireThat(to<0||dst&&idle(dst)&&dst.type==='house'&&dst.members.length<8,'В действующем отряде от двух до восьми человек.')
  requireThat(to!==g?.id,'Этот человек уже в отряде.')
  if(g){
    g.members=g.members.filter(k=>k!==id)
    if(g.lead===id)g.lead=g.members[0]??-1
    if(!g.members.length){
      g.gone='Распущен'
      returnKit(s,g)
    }
  }
  if(dst){
    dst.members.push(id)
    p.status='hired'
  }else p.status='camp'
}
export function form(s:State,selection:number[]){
  const ids=[...new Set(selection)]
  requireThat(ids.length>=2&&ids.length<=8,'Для нового отряда выберите от 2 до 8 человек.')
  requireThat(ids.every(id=>person(s,id)?.status==='camp'),'Для нового отряда нужны свободные люди из резерва.')
  const id=s.teams.length
  const n=s.teams.filter(g=>g.id>=2&&!g.members.includes(16)).length
  const g=squad(id,secondNames[n%secondNames.length],'house',ids,0,s.t)
  for(const k of ids)person(s,k).status='hired'
  s.teams.push(g)
  book(s,'people','story','«'+g.name+'» собрались у входа','Впервые идут вместе. Старший · '+s.names[g.lead],teamLink(g))
}
export function captain(s:State,g:Team,id:number){
  requireThat(idle(g)&&g.type==='house'&&g.members.includes(id),'Старшего выбирают в своём отряде.')
  requireThat(!person(s,id).injured,'Пока на лечении.')
  g.lead=id
}
export function contractFee(s:State,g:Team){return Math.max(4,(g.members.includes(16)?28:g.members.includes(28)?21:13)-3*s.master.word-(peak(s,'inn')?5:0))}
export function terms(s:State,g:Team){
  const elite=g.members.includes(16)
  const needs:string[]=[]
  if(!idle(g))needs.push('Дождитесь возвращения')
  if(s.trust.free<(elite?55:38))needs.push('Доверие искателей '+(elite?55:38))
  if(shortage(s))needs.push('Ещё '+shortage(s)+' мест для ночлега')
  if(g.members.includes(28)&&s.trust.free<58)needs.push('Доверие искателей 58')
  if(elite&&!lit(s,'clinic'))needs.push('Открытая лечебница')
  if(elite&&lit(s,'homes')<2)needs.push('Жилые дворы II')
  return needs
}
export function sign(s:State,g:Team){
  requireThat(g?.type==='free','Договор уже подписан.')
  const list=terms(s,g)
  requireThat(!list.length,list.join(' · '))
  meeting(s)
  if(g.agency)cash(s,g.agency,'contract','Возврат премии при договоре · '+g.name)
  spend(s,contractFee(s,g),'contract','Договор · '+g.name)
  g.type='guest'
  g.agency=0
  g.order='work'
  g.repeat=true
  g.joined=s.t
  for(const p of workers(s,g)){p.grace=s.t+1;p.wait=0;mood(p,6)}
  merit(s,4,'recruit')
  book(s,'people','up','«'+g.name+'» на договоре','Можно выбрать цель и дать снаряжение. Состав и предел риска остаются за старшим.',teamLink(g))
}

export const offerCost = (s:State,g:Team,route:number)=>Math.max(3,5+Math.floor(route/2)+(g.members.includes(16)?3:0)-(s.master.word>=3?3:0))
export function commission(s:State,g:Team,route:number,order:Order){
  requireThat(g?.type==='free'&&idle(g),'Предложение можно сделать вольным, пока они здесь.')
  requireThat(!g.agency,'Уговор заключён на один выход. Можно отменить его до печати.')
  requireThat(s.routes[route]?.reveal,'Нет сведений о пути.')
  requireThat(['seek','work','light'].includes(order),'Такое вольные не принимают.')
  const cost=offerCost(s,g,route)
  spend(s,cost,'contract','Премия за заказ · '+g.name)
  g.route=route;g.order=order;g.agency=cost;g.repeat=false
  book(s,'people','note','Уговор с отрядом «'+g.name+'»','Премия платится за попытку. Если откажутся у входа, вернут деньги.',teamLink(g))
}
export function organize(s:State,g:Team,route:number,order:Order){
  requireThat(g?.type!=='free'&&idle(g),'Свободным предлагают плату, спустившимся посылают помощь.')
  requireThat(s.routes[route]?.reveal,'Этот ход ещё не открыт.')
  requireThat(['work','seek','light','press','train','rest'].includes(order),'Неизвестный уговор.')
  requireThat(g.type==='house'||order!=='press','Старшая не принимает заказ с надрывом.')
  if(g.route!==route)g.via=-1
  g.route=route
  g.order=order
  g.repeat=order!=='train'&&order!=='rest'
}
export function tutor(s:State,id:number,axis:Axis){
  const p=person(s,id),g=party(s,id)
  requireThat(p&&['camp','hired'].includes(p.status)&&(!g||idle(g))&&g?.type!=='free'&&!p.injured,'Для занятия нужен здоровый искатель на службе во дворе.')
  requireThat(!did(s,'teach'+id)&&p.level<8,'Повторное занятие сейчас не поможет.')
  requireThat([0,1,2].includes(axis),'Неизвестное занятие.')
  const price=lessonPrice(s)
  if(bertTeaches(s))stamp(s,'bertLesson')
  else meeting(s)
  spend(s,price,'contract','Наставник · '+s.names[id])
  stamp(s,'teach'+id)
  p.focus=axis
  const gain=lessonGain(s)+folk(id).grow
  train(s,p,gain,'Работа с наставником')
  work(s,'yard',3,price)
  merit(s,1,'train')
  remember(s,p,'Показали, как отрабатывать навык «'+skills[axis]+'». Опыт +'+gain+'.')
}
export const healCost = (s:State,p:Person)=>Math.max(3,(p.injured?14:9)-2*lit(s,'clinic')-(peak(s,'clinic',2)?6:0))
export function heal(s:State,id:number){
  const p=person(s,id),g=party(s,id)
  requireThat(p&&['camp','hired'].includes(p.status)&&(!g||idle(g)),'Человек не в стане.')
  requireThat(p.injured>0||p.pull>0||p.fatigue>0,'Недомоганий нет.')
  requireThat(!did(s,'heal'+id),'Уже приняли сегодня.')
  requireThat(id!==2||s.t>0,'До 10 сентября за Миленом уже ухаживают. Снова пригласить лекаря можно после первой декады.')
  meeting(s)
  const price=healCost(s,p)
  spend(s,price,'help','Лечение · '+s.names[id])
  stamp(s,'heal'+id)
  p.injured=Math.max(0,p.injured-1-Number(lit(s,'clinic')>0))
  p.pull=Math.max(0,p.pull-4-lit(s,'clinic'));p.fatigue=0
  mood(p,10)
  remember(s,p,'Филиал оплатил лекаря.')
  work(s,'clinic',4,price)
  merit(s,2,'help')
  rep(s,'free',2)
  book(s,'people','up',s.names[id]+' · помощь двора',p.injured?'Лечение ещё займёт время.':'Можно выходить.',memberLink(id))
}
export function promise(s:State,id:number){
  const p=person(s,id),g=party(s,id)
  requireThat(p&&['camp','hired'].includes(p.status)&&(!g||idle(g)),'Уговориться можно только во дворе.')
  requireThat(s.stamps['keep'+id]==null,'Человек уже решил дать вам время в этом сезоне.')
  meeting(s)
  const amount=Math.max(4,9+p.level-s.master.word)
  spend(s,amount,'help','Поддержка · '+s.names[id])
  stamp(s,'keep'+id)
  pocket(s,p,amount,'keep')
  p.wait=Math.max(0,p.wait-1)
  p.grace=s.t+1
  mood(p,14)
  remember(s,p,'Вы выдали '+amount+' мон. под честное слово. Решение об отъезде отложено.')
  merit(s,1,'help')
}
export function quitTeam(s:State,g:Team,why:string){
  if(g.gone)return
  if(g.agency&&!g.active){
    cash(s,g.agency,'contract','Возврат премии при отъезде · '+g.name)
    g.agency=0
  }
  g.gone=why
  g.active=null
  g.missing=null
  for(const p of workers(s,g)){
    if(p.status==='hired'){p.status='left';s.exits++}
    remember(s,p,why)
  }
  returnKit(s,g)
  book(s,'people','down','«'+g.name+'» покидают двор',why,'people')
  rep(s,'free',-3)
}
export function leave(s:State,p:Person,why:string,fate:'left'|'dead'|'retired'='left'){
  if(!['hired','camp'].includes(p.status))return
  const g=party(s,p.id)
  if(g&&g.type!=='house'&&fate==='left'&&!g.active&&!g.missing){
    quitTeam(s,g,s.names[p.id]+'. '+why)
    return
  }
  if(g){
    g.members=g.members.filter(k=>k!==p.id)
    if(g.lead===p.id)g.lead=g.members[0]??-1
    if(!g.members.length||g.members.length===1&&g.type!=='house')quitTeam(s,g,'Некому держать вторую верёвку.')
  }
  p.status=fate
  if(fate==='dead')s.deaths++
  else if(fate==='left')s.exits++
  remember(s,p,why)
  rep(s,'free',fate==='retired'?3:fate==='dead'?-10:-2)
  book(s,'people',fate==='retired'?'story':'down',s.names[p.id]+' · '+(fate==='dead'?'запись в книге павших':fate==='retired'?'на покое':'прощание'),why,memberLink(p.id))
}
export function release(s:State,id:number){
  const p=person(s,id)
  requireThat(p?.status==='camp'&&!p.debt,'Сначала переведите человека в резерв и закройте долг.')
  leave(s,p,'Договор прекращён по решению старшины.')
}
export function land(s:State,g:Team,order:Order){
  const studying=order==='train'
  const ids=activeFolk(s,g).map(p=>p.id)
  for(const p of workers(s,g)){
    if(!p.injured&&studying){
      const amount=lessonGain(s)+folk(p.id).grow-1
      train(s,p,amount,'Совместные упражнения')
      p.training++
    }
    const strongRest=!studying||peak(s,'yard')
    p.fatigue=Math.max(0,p.fatigue-(strongRest?6:1))
    p.pull=Math.max(0,p.pull-(strongRest?(spec(s,'clinic',2)?5:3):1))
    if(p.injured&&!studying&&(p.id!==2||p.hurt>1))p.injured=Math.max(0,p.injured-1)
    if(!studying)mood(p,3)
  }
  if(studying&&ids.length>=2){
    teamwork(s,ids,spec(s,'yard')?3:2)
    improveCrew(s,g,ids,1,true)
    work(s,'yard',3,ids.length,ids.length)
  }
  book(s,'people','note','«'+g.name+'» · '+(studying?'тренировка':'передышка'),
    studying?'Здоровые отработали сигналы и улучшили навыки.':'Восстанавливают силы. В этом периоде от них нет добычи.',teamLink(g))
  if(!g.repeat)g.order='work'
}

export function morale(s:State){
  const crowd=shortage(s),home=restAtHome(s)
  const ward=openHouse(s,'oven')?onBooks(s).filter(q=>{
    const group=party(s,q.id)
    return q.injured>1+Number(lit(s,'clinic')>=3)+Number(lit(s,'clinic')>=5)&&!did(s,'hurt'+q.id)&&(!group||idle(group))
  }).sort((a,b)=>b.injured-a.injured||a.id-b.id)[0]:undefined
  for(const p of onBooks(s)){
    const g=party(s,p.id)
    if(!['hired','camp'].includes(p.status)||g?.active||g?.missing)continue
    const name=s.names[p.id]
    const wasWounded=!!p.injured
    if(p.injured&&!did(s,'hurt'+p.id)){
      const med=lit(s,'clinic')
      p.injured=Math.max(0,p.injured-1-Number(med>=3)-Number(med>=5))
      if(p===ward){
        p.injured--
        activity(s,'oven',name+' · лечение короче на декаду.')
        remember(s,p,'Тёплая лежанка у соседей. Лечение короче на декаду.')
        book(s,'people','up',name+' · у Большой печи','Соседи сократили лечение на декаду.','house.oven')
      }
      if(!p.injured)book(s,'people','up',name+' · снова в строю','Разрешили спуск после лечения.',memberLink(p.id))
    }
    p.fatigue=Math.max(0,p.fatigue-home.fatigue)
    p.pull=Math.max(0,p.pull-home.pull)
    if(p.pull>=lureLimit(s)){
      if(!p.debt&&p.grace<s.t){
        leave(s,p,'Тяга глубины. Ночью у заставы остался пустой кошель. Следы ведут под камень.')
        continue
      }
    }else if(p.pull>=lureLimit(s)-3){
      book(s,'people','down',name+' · тянет вниз','Сон не идёт. Поможет отдых, настой или лечение.',memberLink(p.id))
    }
    if(!p.money)mood(p,-2)
    if(crowd)mood(p,-5)
    else if(spec(s,'inn'))mood(p,2)
    if(peak(s,'bath'))mood(p,2)
    if(s.master.word>=4)mood(p,2)
    if(p.fatigue>=4)mood(p,-3)
    const v=options(s,p)
    if(!v.asks.length){
      if(p.wait>0)remember(s,p,'Условия наладились. Можно остаться.')
      p.wait=0
      mood(p,1)
    }else if(!v.grace&&!wasWounded&&!p.debt){
      mood(p,-3)
      p.wait++
      const remain=Math.max(0,waitLimit(s,p)-p.wait)
      const ask=v.asks.join(', ')
      if(!remain){
        leave(s,p,'Несколько декад ждали перемен. Так и не получили необходимого — '+ask+'.')
        continue
      }
      if(p.wait===1||remain<=1){
        const msg=ask+'. До решения об отъезде '+remain+' дек.'
        remember(s,p,msg)
        book(s,'people','down',name+' · '+(remain===1?'готов отбыть':'просит перемен'),msg,memberLink(p.id))
      }
    }
  }
  if(s.master.word>=4)rep(s,'free',1)
}
// A request at the gate is visible for three complete periods. Experienced travellers
// check reputation before coming to the inn, so a good report can affect recruitment.
export function riverParty(s:State){
  if(!landRank(s,'street')||person(s,28).status!=='away')return
  const g=squad(s.teams.length,'Речные','free',[28,29,30],s.routes[4].reveal?4:2,s.t)
  for(const p of workers(s,g)){
    p.status='hired';p.available=s.t;p.grace=s.t+1;p.money=15
  }
  practice(s,g.members,4)
  s.teams.push(g)
  book(s,'people','story','Речные разобрали плот',s.names[28]+' привела ещё двоих. Сами выбирают, куда идти. Чтобы снаряжать их и назначать выходы, предложите договор.',teamLink(g))
  return g
}
export function arrive(s:State){
  for(const p of s.folks){
    if(p.id>=16&&!byPost.includes(p.id))continue
    if(p.status==='loose'&&s.t>=p.available+3){
      p.status='left'
      remember(s,p,'Не дождались ответа. Место занято у соседей.')
      book(s,'people','note',s.names[p.id]+' · больше не ждёт','На переправе нашли другое дело.',memberLink(p.id))
    }
    if(p.status!=='away'||s.t<p.available)continue
    if(!byPost.includes(p.id)&&s.trust.free+8<needRep(s,p.id))continue
    p.status='loose'
    p.available=s.t
    book(s,'people','up',s.names[p.id]+' у ворот',folk(p.id).job+'. Готовы ждать предложения три декады.',memberLink(p.id))
  }
  const visitors=s.teams.some(g=>g.id>=2&&g.members.includes(16))
  const sta=person(s,16)
  if(!visitors&&sta.status==='away'&&s.t>=3&&s.trust.free>=(s.t===3?58:45)&&lit(s,'inn')>=1){
    const g=squad(s.teams.length,'Белые совы','free',[16,17,18,19],s.routes[4].reveal?4:2,s.t)
    for(const p of workers(s,g)){
      p.status='hired';p.available=s.t;p.grace=s.t+1;p.money=14
    }
    practice(s,g.members,4)
    s.teams.push(g)
    book(s,'people','story','Четверо у причала','Хелва услышала про двор. «Белые совы» ходят сами по себе. Их можно удержать на договоре.',teamLink(g))
  }
}
