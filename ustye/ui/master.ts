import type { Origin, Preview, ProgressSource } from '../sim/types'
import { evening } from './insight'
import { origins } from '../sim/data'
import { activeFolk, d10, harmony, month, shortDate, sum, team, xpNeed } from '../sim/core'
import { arts, artNames, bonusDay, dayBlock, dayName, freeDay, personalDay, targets, usedDay, xpNames } from '../sim/master'
import { preview } from '../sim/forecast'
import { canMove, news } from '../sim/maze'
import { s } from './state'
import { B, C, I, aside, chip, empty, face, item, modal, more, note, optionsOf, pct, rnk, small, split, sub, words } from './common'

export function personalKey(){
  const m=s.master,used=usedDay(s)
  return split(B('open:experience',I('book',16)+' Журнал опыта','link'),
    m.level<4?chip('С IV уровня · личное участие'):B('open:personal',freeDay(s)?'Выделить день':'Личное участие',
      freeDay(s)?'btn sm teal':'link'))+
    (used?note(artNames[used.art]+' · '+used.name+'. Следующий личный день '+(s.t<6?'в начале месяца.':'за пределами осени.')):'')+
    note('Каждый уровень даёт очко. На III открывается особый приём, на IV можно лично помочь раз в месяц.')
}
export function experience(){
  const m=s.master,all=sum(m.history.map(x=>x.value))
  const total=(from:ProgressSource)=>sum(m.history.filter(x=>x.from===from).map(x=>x.value))
  const sorted=(Object.keys(xpNames) as ProgressSource[]).sort((a,b)=>total(b)-total(a))
  return modal('Старшина · уровень '+m.level,'Откуда взялся опыт',
    aside('За осень <b>'+all+'</b>. '+(m.level===12?'Высший уровень.':'До нового уровня ещё <b>'+(xpNeed(m.level)-m.xp)+'</b>.')+
      ' В конце декады начисляется одно очко опыта за управление и ещё по одному за каждую занятую встречу.','teal','xp')+
    sub('Что удалось освоить','<small>Опыт за осень</small>')+
    sorted.map(k=>split(xpNames[k],'<b>'+total(k)+'</b>','fact')).join('')+
    (all?sub('По декадам'):'')+Array.from({length:Math.min(9,s.t+1)},(_,i)=>Math.min(8,s.t)-i).map(t=>{
      const list=m.history.filter(a=>a.turn===t)
      return list.length?more(d10(t)+' · +'+sum(list.map(a=>a.value)),
        list.map(a=>split(xpNames[a.from],'<b>+'+a.value+'</b>','fact')).join('')+
        (s.reports[t]?small('open:report.'+t,'Открыть сводку'):'')
      ):''
    }).join(''),B('close','Вернуться','btn primary'))
}
function dayOutcome(q:Preview){return q.hold||q.stop&&'Отказ'||pct(q.clear)+' / '+pct(q.injured)+' / '+pct(q.risk)}
function dayRow(art:Origin,id:number){
  const block=dayBlock(s,art,id),title=dayName(s,art,id)
  const g=art==='word'?team(s,id):undefined
  const x=art==='craft'?s.kit.find(a=>a.id===id):null
  const p=art==='ink'?s.routes[id]:null
  const icon=g?face(g.lead,44):x?item(x.good,42):I('map',26)
  const tags:string[]=[]
  if(p){
    tags.push(news(s,p))
    if(s.t<8&&canMove(s,p,s.t+1))tags.push('Ждут сдвиг')
    if(p.permanent)tags.push('Есть ориентир')
  }
  if(g)tags.push('Сыгранность '+pct(harmony(s,activeFolk(s,g).map(a=>a.id))))
  if(x)tags.push(rnk(x.quality),x.left+' вых.')
  const outcomes:string[]=[]
  if(!block){
    const future=structuredClone(s)
    personalDay(future,art,id)
    if(g)outcomes.push(evening(s,future,g.id))
    if(x||g)outcomes.push(future.master.days.at(-1)!.text)
    const compare=(teamID:number)=>{
      const before=dayOutcome(preview(s,team(s,teamID))),after=dayOutcome(preview(future,team(future,teamID)))
      if(before!==after)outcomes.push('<b>'+team(s,teamID).name+' · '+before+' → '+after+'</b>')
    }
    if(x&&x.owner!==null)compare(x.owner)
    if(g)compare(g.id)
    if(p)for(const a of s.teams)if(!a.gone&&!a.active&&!a.missing&&a.route===id)compare(a.id)
  }
  return C('day.'+art+'.'+id,icon+'<span class="grow"><b>'+title+'</b><small>'+words(tags)+'</small>'+
    (block?'<small>'+block+'</small>':outcomes.map(t=>'<small>'+t+'</small>').join(''))+'</span>'+
    (block?'':I('chevron',16)),'rowbtn','Посвятить этому личный день',block)
}
export function personal(id?:string){
  const art=arts.find(k=>k===id)||arts.find(k=>s.master[k])||'ink'
  const high=bonusDay(s,art)===2
  const lines:Record<Origin,string>={
    ink:'Лист станет свежим. На целевом участке до конца следующей декады сохранится нынешний ход. Подходы, добыча и случайные опасности по-прежнему меняются.'+(high?' Останется постоянный ориентир.':' С III ступени останется постоянный ориентир.'),
    word:'Каждый здоровый участник снимает до '+(high?3:2)+' усталости, получает до 8 настроения. Каждая пара получит '+(high?2:1)+' к сыгранности.'+(high?'':' С III ступени сильнее действуют отдых и сыгранность.'),
    craft:'В местной мастерской улучшите одну вещь на '+(high?'две ступени':'одну ступень')+' до VI и продлите её службу на один выход. Поможете мастерам набрать 3 опыта.'+(high?'':' С III ступени качество растёт на две ступени.')
  }
  const opts=targets(s,art)
  const past=s.master.days.slice().reverse()
  return modal('Старшина · '+month(Math.min(8,s.t)),'Личное участие',
    (freeDay(s)?aside('Раз в месяц можно выделить один день. Встречи и серебро останутся у вас. '+(s.t%3===2?'<b>Сегодня последний шанс в месяце.</b>':'Неиспользованный день сгорает в конце месяца.'),'teal','quill')+
    optionsOf(arts.map(a=>['art:'+a,origins[a].name+' '+rnk(s.master[a])]),'art:'+art)+
    sub(artNames[art])+
    note(lines[art])+
    (!s.master[art]?aside('Сначала освойте первую ступень. '+small('open:master','Умения старшины'),'warn'):
      opts.length?note('Нажмите на строку, чтобы выбрать. Для назначенных походов цифры до и после показывают успех / травму или пропажу / только пропажу.')+
        opts.map(n=>dayRow(art,n)).join(''):empty('Сейчас подходящих целей нет.')):!s.end?aside(s.master.level<4?'Личное участие откроется на IV уровне.':'На этот месяц день уже занят.'+(s.t<6?' С первого числа снова можно выбрать любую освоенную школу.':''),'teal','check'):'')+
    (past.length?sub('На что ушло время')+past.map(d=>split('<b>'+artNames[d.art]+'</b> · '+d.name,chip(shortDate(d.turn)))+note(d.text)).join(''):''),
    B('close','Вернуться','btn primary'),'medium')
}
