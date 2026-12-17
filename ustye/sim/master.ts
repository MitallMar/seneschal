import type { Origin, ProgressSource, State } from './types'
import { levels, origins, parts } from './data'
import { activeFolk, book, crews, harmony, idle, lit, minmax, remember, requireThat, sum, team } from './core'
import { annotate, canMove, fresh, siteName } from './maze'
import { teamwork } from './links'
import { places, wares } from './shops'
import { work } from './town'

export const xpNames:Record<ProgressSource,string>={
  visit:'Управление и встречи',recruit:'Люди и договоры',train:'Обучение искателей',
  road:'Разведка и ориентиры',gear:'Находки из глубины',success:'Удачные походы',craft:'Рост заведений',
  town:'Стройка и межевание',help:'Помощь и спасение',letters:'Письма и обещания',charter:'Месячный план',pacts:'Подряды'
}
export const artNames:Record<Origin,string>={
  ink:'Дежурство у карты',word:'Вечер за одним столом',craft:'Подгонка по руке'
}
export const arts=Object.keys(artNames) as Origin[]
export const usedDay=(s:State)=>s.master.days.find(d=>Math.floor(d.turn/3)===Math.floor(s.t/3))
export const freeDay=(s:State)=>!s.end&&s.master.level>=4&&!usedDay(s)
export function bonusDay(s:State,art:Origin){return s.master[art]>=3?2:1}
export function targets(s:State,art:Origin):number[]{
  if(art==='ink')return s.routes.filter(p=>p.reveal&&p.id>=2).map(p=>p.id).reverse()
  if(art==='word')return crews(s).filter(g=>idle(g)).map(g=>g.id)
  return s.kit.filter(x=>x.owner===null||idle(team(s,x.owner))).map(x=>x.id)
}
export function dayBlock(s:State,art:Origin,id:number){
  if(!arts.includes(art))return 'Такого умения нет.'
  if(!freeDay(s))return s.end?'Осень закончилась.':s.master.level<4?'Откроется на IV уровне.':'Вы уже посвятили этому день в этом месяце.'
  if(!s.master[art])return 'Нужна хотя бы I ступень · '+origins[art].name+'.'
  if(!targets(s,art).includes(id))return 'Цель сейчас недоступна.'
  if(art==='ink'){
    const p=s.routes[id]
    if(fresh(s,p)&&p.anchor>=s.t+1)return 'Этот путь уже закреплён.'
  }else if(art==='word'){
    const g=team(s,id)
    if(activeFolk(s,g).length<2)return 'У стола должны собраться хотя бы двое здоровых.'
  }else{
    const x=s.kit.find(a=>a.id===id)!
    if(!lit(s,parts[x.good]))return 'Нужно открыть заведение · '+places[parts[x.good]].n+'.'
    if(x.quality===6)return 'Высшее качество.'
  }
  return ''
}
export function dayName(s:State,art:Origin,id:number){
  if(art==='ink')return siteName(id)
  if(art==='word')return '«'+team(s,id).name+'»'
  const x=s.kit.find(a=>a.id===id)!
  return wares[x.good].n+' · '+(x.owner===null?'кладовая':team(s,x.owner).name)
}
// Only one such day per calendar month, independent of the normal appointment allowance.
// In each case the affected state is the same one used by the normal preview and resolution.
export function personalDay(s:State,art:Origin,id:number){
  const block=dayBlock(s,art,id)
  requireThat(!block,block)
  const name=dayName(s,art,id),n=bonusDay(s,art)
  let text='',link=''
  if(art==='ink'){
    const p=s.routes[id]
    const turned=canMove(s,p,s.t+1)
    annotate(s,id,'Старшина',n===2)
    p.anchor=Math.max(p.anchor,s.t+1)
    work(s,'office',2)
    text='Сверили карту и закрепили тросы.'+(s.t<8?' До конца следующей декады на участке сохранятся нынешние условия.':'')+
      (turned&&s.t<8?' Сдвиг удалось обойти.':'')+(p.permanent?' В своде остался ориентир.':'')
    link='maze.'+id
  }else if(art==='word'){
    const g=team(s,id),folk=activeFolk(s,g),ids=folk.map(p=>p.id)
    const old=harmony(s,ids)
    const fatigue=sum(folk.map(p=>Math.min(p.fatigue,n+1)))
    for(const p of folk){
      p.fatigue=Math.max(0,p.fatigue-n-1)
      p.mood=minmax(p.mood+8,0,100)
      remember(s,p,'За столом старшины проговорили до первых петухов. Теперь знаю, как подать свой знак.')
    }
    teamwork(s,ids,n)
    work(s,'inn',2,0,ids.length)
    text='Сыгранность здоровых '+old+'% → '+harmony(s,ids)+'%. На всех снято усталости · '+fatigue+'. Настроение каждого до +8.'
    link='team.'+id
  }else{
    const x=s.kit.find(a=>a.id===id)!
    const before=x.quality
    x.quality=Math.min(6,before+n)
    x.max++
    x.left++
    x.source+=' · Подгонка старшины'
    work(s,parts[x.good],3,0,0)
    text='Качество '+levels[before]+' → '+levels[x.quality]+'. Ещё один выход. '+places[parts[x.good]].n+' получает 3 опыта.'
    link='stock'
  }
  s.master.days.push({turn:s.t,art,who:id,name,text})
  book(s,'office','story',artNames[art]+' · '+name,text,link)
}
