import type { State } from '../sim/types'
import { levels, risks, status } from '../sim/data'
import { doors, byOwner } from '../sim/homes'
import { d10, onBooks, person, plus, shortDate, signed, sum, team } from '../sim/core'
import { siteName } from '../sim/maze'
import { places, sites } from '../sim/shops'
import { pivots, preferred, retell, type Parallel, type Pivot, type Stop } from '../sim/revisit'
import { run, s, ui, emptySlot, temporary } from './state'
import { B, I, aside, chip, empty, esc, modal, more, note, small, split, sub, words } from './common'
import { actionName } from './action'

const diff=(a:number,b:number,less=false)=>a===b?'—':
  '<span class="'+((b>a)!==less?'positive':'negative')+'">'+plus(b-a)+'</span>'
const select=(id:string,label:string,items:string[],selected:number)=>
  `<label class="rewind-label"><span>${label}</span>
    <select data-story="${id}" aria-label="${label}">${items.map((text,k)=>`<option value="${k}"${k===selected?' selected':''}>${esc(text)}</option>`).join('')}</select>
  </label>`
const display=(x:Pivot)=>{
  if(x.implicit){
    const [k,v]=x.command.split('.')
    if(k==='rescue'||k==='signal')return team(x.at,+v).name+' · без помощи'
    return 'Без приказа · '+actionName(x.at,x.command)
  }
  return (x.index+1)+'. '+actionName(x.at,x.command)
}
function result(q:State){
  return q.end==='won'?'Дом сохранён':q.end==='lost'?'Грамота отозвана':'Игра продолжается'
}
function comparison({original:a,altered:b}:Parallel){
  const successes=(q:State)=>q.tales.filter(x=>['safe','touch'].includes(x.result.kind)).length
  const metrics:[string,number,number,boolean?][]=[
    ['Внесли',a.collected,b.collected],['Касса',a.cash,b.cash],['Долг',a.debt,b.debt,true],
    ['Отряды на службе',signed(a).length,signed(b).length],['Искатели',onBooks(a).length,onBooks(b).length],
    ['Удачных выходов',successes(a),successes(b)],['Травмы',a.wounded,b.wounded,true],
    ['Погибли',a.deaths,b.deaths,true],['Ушли',a.exits,b.exits,true],
    ['Недостача товара',a.lost,b.lost,true],['Доверие искателей',a.trust.free,b.trust.free],
    ['Доверие владетеля',a.trust.lord,b.trust.lord],['Доверие гильдии',a.trust.guild,b.trust.guild],
    ['Доверие жителей',a.trust.locals,b.trust.locals],['Ступень старшины',a.master.level,b.master.level],
    ['Опыт старшины',sum(a.master.history.map(x=>x.value)),sum(b.master.history.map(x=>x.value))],
    ['Вкладчики',a.reports.at(-1)!.city.owners,b.reports.at(-1)!.city.owners],
    ['Именные вещи',a.emblems.length,b.emblems.length],
    ['Собственные дома',a.homes.length,b.homes.length],
    ['Слово сдержано',a.vows.filter(w=>w.result==='kept').length,b.vows.filter(w=>w.result==='kept').length],
    ['Общие заказы',sum(a.pools.map(z=>z.history.length)),sum(b.pools.map(z=>z.history.length))],
    ['Связки ключей',a.reports.at(-1)!.city.keys,b.reports.at(-1)!.city.keys]
  ]
  return '<div class="comparison-table rewind-changes"><div><b>К этому дню</b><b>Было</b><b>Стало бы</b><b>Разница</b></div>'+
    metrics.filter((r,i)=>i<2||r[1]!==r[2]).map(([title,x,y,reverse])=>
      `<div><span>${title}</span><b>${x}</b><b>${y}</b><b>${diff(x,y,reverse)}</b></div>`).join('')+'</div>'
}
function peopleAndSites({original:a,altered:b}:Parallel){
  const rows:string[]=[]
  for(const p of a.folks){
    const q=person(b,p.id)
    if(p.status!==q.status)rows.push(split(s.names[p.id],status[p.status]+' → '+status[q.status],'fact'))
    else{
      const home=(v:State)=>{const x=byOwner(v,p.id);return x?doors[x.key].name:'без дома'}
      const changed=words([
        home(a)!==home(b)?home(a)+' → '+home(b):'',
        p.money!==q.money?'монеты '+p.money+' → '+q.money:'',
        p.tours!==q.tours?'выходы '+p.tours+' → '+q.tours:'',
        p.level!==q.level?'уровень '+p.level+' → '+q.level:'',
        p.injured!==q.injured?'лечение '+p.injured+' → '+q.injured+' дек.':'',
        !!p.stake!==!!q.stake?q.stake?'появился вклад':'нет вклада':''
      ])
      if(changed)rows.push(split(s.names[p.id],changed,'fact'))
    }
  }
  for(const id of sites){
    const first=a.street[id],other=b.street[id]
    const path=(w:typeof first)=>w.path==='none'?'':places[id].branches[w.path==='one'?0:1][0]+
      (w.path2==='none'?'':' · '+places[id].mastery[w.path2==='one'?0:1][0])
    if(first.level!==other.level||path(first)!==path(other)||first.xp!==other.xp){
      const what=(w:typeof first)=>w.level?words([levels[w.level],w.level<5?w.xp+' опыта':'',path(w)]):'закрыто'
      rows.push(split(places[id].n,what(first)+' → '+what(other),'fact'))
    }
  }
  return rows.length?more('Люди и заведения · '+rows.length,rows.join('')):''
}
function outings(rows:Parallel[]){
  const differences:string[]=[]
  for(const {original,altered,t} of rows){
    const label=(q:State,n:string)=>{
      const x=q.tales.find(x=>x.turn===t&&team(q,x.team).name===n)
      return x?siteName(x.route)+' · '+risks[x.result.kind]+' · '+x.gross:'Нет возврата'
    }
    const names=new Set([original,altered].flatMap(q=>q.tales.filter(x=>x.turn===t).map(x=>team(q,x.team).name)))
    for(const n of names){
      const actual=label(original,n),other=label(altered,n)
      if(actual!==other)differences.push(`<div class="rewind-out"><b>${shortDate(t)} · ${n}</b>
        <small>Было · ${actual}</small><small>Стало бы · ${other}</small></div>`)
    }
  }
  return differences.length?more('Что привезли бы отряды · '+differences.length,differences.join('')):''
}
const stopped=(x:Stop)=>aside('<b>'+d10(x.t)+' · '+(x.command?esc(actionName(x.before,x.command)):'Печать')+'</b><br>'+
  esc(x.why)+' Из-за этого дальше повторить распоряжения нельзя.','warn','caution')
function series(rows:Parallel[],stop?:Stop){
  if(!rows.length)return (stop?stopped(stop):'')+empty('Эту декаду с такой заменой закрыть не получится.')
  const last=rows.at(-1)!
  const {original:a,altered:b}=last
  const summary=result(a)+' → '+result(b)
  return (a.end||b.end?aside('<b>'+summary+'</b>'+(b.end?'<br>'+b.reason:''),b.end==='won'?'teal':b.end?'warn':'','flag'):'')+
    sub('Что изменилось',chip('К '+shortDate(last.t)))+
    comparison(last)+
    (stop?stopped(stop):'')+
    outings(rows)+peopleAndSites(last)+
    (rows.length<2?'':more('Взнос и касса по декадам',`<div class="comparison-table rewind-changes">
      <div><b>Срок</b><b>Взнос</b><b>Касса</b><b>Люди</b></div>
      ${rows.map(({t,original:x,altered:y})=>`<div><span>${shortDate(t)}</span>
        <b>${diff(x.collected,y.collected)}</b><b>${diff(x.cash,y.cash)}</b>
        <b>${diff(onBooks(x).length,onBooks(y).length)}</b></div>`).join('')}</div>
      ${note('В таблице разница с вашей партией к очередному утру.')}`))
}
export function revisit(key:string){
  const [t,i,j]=key.split('.').map(Number)
  const list=pivots(run,t)
  const index=list[i]?i:preferred(list),p=list[index]
  if(!p)return modal('Барка · '+d10(t),'Нет записей',note('За эту декаду нет отдельных решений для сравнения.'),B('close','Закрыть','btn primary'))
  const variant=p.choices[j]!==undefined?j:0
  const outcome=retell(run,p,p.choices[variant])
  const plan=display(p)
  return modal('Книга двора · '+d10(t),'Что, если бы…',
    `<div class="rewind-grid">
      ${select('day','Декада',run.turns.map((_,t)=>d10(t)),t)}
      ${select('order','Как было',list.map(display),index)}
      ${select('choice','Один другой выбор',p.choices.map(cmd=>cmd?actionName(p.at,cmd):'Снять это распоряжение'),variant)}
    </div>
    ${note('<b>'+esc(plan)+'</b>. Меняется только разбор на экране. Повторяем следующие приказы при том же имени осени, до последней поставленной печати или первой помехи.')}
    ${series(outcome.rows,outcome.stop)}
    ${note('Цифры за всю осень к указанному утру, включая известия после барки. Показаны изменения в составе и работе отрядов, развитии людей и заведений.')}
    ${s.end?small('open:retryAt.'+t,'Сыграть заново с утра этой декады '+I('arrow',15)):''}`,
    (t>0?small('past:'+(t-1),'‹ Раньше'):'')+
    (t+1<run.turns.length?small('past:'+(t+1),'Позже ›'):'')+B('close','К записям','btn primary'),'medium')
}
export function confirmRetry(t:number){
  const slot=emptySlot()
  const available=!temporary(ui.slot)&&slot&&slot!==ui.slot
  return modal('Ещё одна попытка',d10(t),note('Новая партия начнётся утром выбранной декады. В ней останутся только распоряжения из прошлых декад. Другой выбор из разбора можно сделать самостоятельно.')+
    (available?aside('Новая запись займёт ячейку '+slot+'. Итог вашей осени останется в ячейке '+ui.slot+'.','teal','book'):
      aside('Свободной ячейки нет или браузер запретил запись. Можно скачать начало этой декады как отдельную партию.','warn','book')),
    B('close','Отмена','btn soft')+B((available?'fork:':'forkFile:')+t,available?'Начать в новой ячейке':'Скачать начало декады','btn primary'))
}
