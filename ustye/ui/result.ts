import type { Run, State } from '../sim/types'
import { levels, modes, risks, skills } from '../sim/data'
import { keyChange } from './cargo'
import { d10, numberWord, person, plus, sum, team } from '../sim/core'
import { siteName } from '../sim/maze'
import { xpNames } from '../sim/master'
import { methods } from '../sim/crews'
import { places } from '../sim/shops'
import { settlement, type Settlement } from '../sim/result'
import { run, s } from './state'
import { B, I, aside, chip, face, h, metric, modal, more, note, siteIcon, small,
  split, sub, tally, words } from './common'

// A run only appends closed decades. Share one read-only reconstruction between
// the report and its detail view. Undo and other drafts never enter this cache.
let cached:{file:Run;at:number;value:Settlement}|undefined
export function snapshot(t:number){
  if(!cached||cached.file!==run||cached.at!==t)cached={file:run,at:t,value:settlement(run,t)}
  return cached.value
}
function lives(x:Settlement){
  const {untouched:a,result:b}=x
  if(!a)return ''
  const saved=b.folks.filter(p=>p.status!=='dead'&&person(a,p.id).status==='dead')
  const lost=b.folks.filter(p=>p.status==='dead'&&person(a,p.id).status!=='dead')
  return [saved.length?'Благодаря вам в живых · '+saved.map(p=>b.names[p.id]).join(', ')+'.':'',
    lost.length?'По прежнему плану в живых · '+lost.map(p=>b.names[p.id]).join(', ')+'.':''].filter(Boolean).join(' ')
}
const receipt=(x:State,t:number)=>x.reports[t].levy-(x.reports[t-1]?.levy||0)
const short=(x:Settlement)=>{
  const {result:b,untouched:a,t}=x
  if(!a)return 'Без ваших решений не хватило бы '+x.shortage+' мон. на припасы.'
  if(!x.history)return 'Сохранили утренний план. Открыть, кто чему научился.'
  if(a.end!==b.end&&!!(a.end||b.end))return b.end==='won'?'Без новых распоряжений семья потеряла бы дом.':
    a.end==='won'?'С утренним планом удалось бы сохранить дом.':b.end==='lost'?'Без новых приказов двор мог бы продолжить.':'Без новых приказов грамоту отозвали бы раньше.'
  if(lives(x))return lives(x)
  if(receipt(a,t)!==receipt(b,t))return 'Без новых приказов в план пошло бы '+receipt(a,t)+' вместо '+receipt(b,t)+'.'
  if(b.exits!==a.exits)return 'Без новых приказов уехало бы '+(a.exits-x.morning.exits)+' вместо '+(b.exits-x.morning.exits)+'.'
  if(b.wounded!==a.wounded)return 'Без новых приказов травм за декаду · '+(a.wounded-x.morning.wounded)+' вместо '+(b.wounded-x.morning.wounded)+'.'
  return 'Взнос тот же.'+(b.cash!==a.cash?' Без ваших решений в кассе было бы '+a.cash+' вместо '+b.cash+'.':' Сравнить опыт и отношения.')
}
export function outcomeButton(t:number){
  const x=snapshot(t),c=x.changes
  const up=c.people.filter(p=>p.up).length,sites=c.shops.filter(w=>w.up).length
  const what=words([c.rank?'Старшина ↑ '+x.result.master.level:'',up?'Новые уровни у искателей · '+up:'',sites?'Рост заведений · '+sites:''])
  return B('open:outcome.'+t,I('xp',23)+'<span class="grow"><b>'+(what||'Что изменилось за десять дней')+'</b><small>'+short(x)+'</small></span>'+I('chevron',17),
    'rowbtn result-button','Рост, расчёт без новых распоряжений и итоги выходов')
}
function effect(x:Settlement){
  const {result:b,untouched:a,t}=x
  if(!a)return aside(short(x)+' Декаду нельзя было закрыть.','warn','caution')
  if(!x.history)return note('Новых приказов не было. Вы дали отрядам исполнить прежние договорённости. Чтобы проверить один другой выбор, откройте «Что, если бы…».')
  const rows:[string,number,number,boolean?][]=[
    ['Взнос за 10 дней',receipt(a,t),receipt(b,t)],['В кассе',a.cash,b.cash],['Долг',a.debt,b.debt,true],
    ['Травмы',a.wounded,b.wounded,true],['Погибли',a.deaths,b.deaths,true],['Уехали',a.exits,b.exits,true],
    ['Искатели',a.trust.free,b.trust.free],['Жители',a.trust.locals,b.trust.locals],['Владетель',a.trust.lord,b.trust.lord],
    ['Гильдия',a.trust.guild,b.trust.guild],['Занято мест',a.reports[t].folk,b.reports[t].folk],
    ['Всего мест',a.reports[t].rooms,b.reports[t].rooms],
    ['Опыт старшины',sum(a.master.history.filter(r=>r.turn===t).map(r=>r.value)),x.changes.master],
    ['Вкладчики',a.reports[t].city.owners,b.reports[t].city.owners]
  ]
  const label=(w:State,n:number)=>{
    const y=w.tales.find(z=>z.turn===t&&z.team===n)
    if(y)return siteName(y.route)+' · '+modes[y.order].name+' · '+risks[y.result.kind]+' · '+y.gross
    const g=team(w,n)
    return g?.active?'В пути · '+siteName(g.active.route):'Нет возврата'
  }
  const ids=new Set([a,b].flatMap(w=>w.tales.filter(z=>z.turn===t).map(z=>z.team)))
  const details=[...ids].filter(k=>label(a,k)!==label(b,k))
  return `<div class="comparison-table rewind-changes effect-table">
    <div><b>К расчёту</b><b>Как прежде</b><b>По приказам</b><b>Разница</b></div>
    ${rows.filter(([,a,b],i)=>i<2||a!==b).map(([name,left,right,less])=>{
      const gap=right-left
      return `<div><span>${name}</span><b>${left}</b><b>${right}</b><b class="${gap?(gap<0)===!!less?'positive':'negative':''}">${gap?plus(gap):'—'}</b></div>`
    }).join('')}</div>
    ${a.end!==b.end?aside(short(x),b.end==='lost'?'warn':'teal','flag'):''}
    ${lives(x)?aside(lives(x),a.deaths>b.deaths?'teal':'warn','flag'):''}
    ${details.map(k=>{
      const y=b.tales.find(z=>z.turn===t&&z.team===k)
      const rival=y?.quote.others&&y.quote.alone>y.quote.claim
      const why=rival?'Спор за жилу · до встречи '+y.quote.claim+' вместо '+y.quote.alone:y&&keyChange(y)
      return `<div class="rewind-out"><b>${(team(b,k)||team(a,k)).name}</b>
      <small>Как прежде · ${label(a,k)}</small><small>По приказам · ${label(b,k)}</small>
      ${why?'<small>'+why+'</small>':''}</div>`
    }).join('')}
    ${note('Сравниваем с той же декадой без новых распоряжений. Сохранились прежние назначения, обычные ответы на письма, свободный выбор вольных и та же осень. Деньги и доверие показаны к следующему утру или концу игры.')}`
}
function progress(x:Settlement){
  const c=x.changes
  const earnings=c.gained.map(r=>split(xpNames[r.from],tally(r.value),'fact')).join('')
  const people=c.people.map(({p,xp,up,skills:g,gear,power,health})=>{
    const additions=words([...g.map((n,k)=>n?skills[k]+' '+plus(n):''),power?'сила '+plus(power):'',
      gear?'снаряжение '+plus(gear):'',health>0?'лечение '+p.injured+' дек.':health<0?p.injured?'лечиться ещё '+p.injured+' дек.':'снова здоров':''])
    return B('open:hero.'+p.id,face(p.id,36)+`<span class="grow"><b>${s.names[p.id]}</b>
      ${up?chip('↑ '+levels[p.level],'ok'):''}${additions?'<small>'+additions+'</small>':''}</span>
      ${xp?'<b>+'+xp+' опыта</b>':''}${I('chevron',15)}`,'rowbtn')
  }).join('')
  const shops=c.shops.map(({k,w,last,up,xp,jobs,branch})=>B('open:site.'+k,
    I(siteIcon[k],20)+`<span class="grow"><b>${places[k].n}</b> ${up?chip((last.level?'↑ ':'Открыто · ')+levels[w.level],'ok'):''}
      <small>${words([jobs&&numberWord(jobs,'работа','работы','работ')||'',branch?'выбрали специализацию':'',w.level===5?'высшая ступень':''])}</small></span>
      ${xp?'<b>+'+xp+' опыта</b>':''}${I('chevron',15)}`,'rowbtn')).join('')
  const crews=c.crews.map(({g,xp})=>B(team(s,g.id)?.gone?'open:people':'team:'+g.id,
    face(g.lead,34)+'<span class="grow"><b>'+g.name+'</b>'+(g.tactic?'<small>'+methods[g.tactic].name+'</small>':'')+'</span><b>+'+xp+' опыта</b>'+I('chevron',15),'rowbtn')).join('')
  return `${h('Кто чему научился')}
    ${B('open:experience',face(s.start.portrait,43)+'<span class="grow"><b>Старшина · уровень '+x.result.master.level+'</b></span><b>+'+c.master+' опыта</b>'+I('chevron',15),'rowbtn')}
    ${more('За что начислен опыт старшине',earnings)}
    ${crews?sub('Отряды')+crews:''}
    ${people?sub('Люди')+people:''}
    ${shops?sub('Заведения')+shops:''}
    ${note('Показан зачтённый опыт за эту декаду. Нажмите на строку, чтобы перейти к текущему состоянию.')}`
}
export function outcome(t:number){
  const x=snapshot(t),c=x.changes,f=x.forecast,r=x.result.reports[t]
  const added=words([c.opened.length?'Новый путь · '+c.opened.map(y=>siteName(y.id)).join(', '):'',
    c.marks.length?'Ориентир · '+c.marks.map(y=>siteName(y.id)).join(', '):''])
  return modal('После печати · '+d10(t),'Что дали десять дней',
    `<div class="metrics tight">${metric('Ждали груза',f.low+'–'+f.high)}${metric('Приняли',r.posted)}
     ${metric('Ждали в план','≈ '+Math.round(f.likely/25))}${metric('Внесли',receipt(x.result,t))}</div>
    ${added?aside(added,'teal','map'):''}
    ${h('Вклад ваших решений',chip(numberWord(x.history,'приказ','приказа','приказов')))}
    ${effect(x)}
    ${progress(x)}`,
    small('open:past.'+t,'Что, если бы…')+B('close','Назад','btn primary'),'medium')
}
