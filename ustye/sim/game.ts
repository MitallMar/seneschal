import type { Address, Axis, Choice, Cmd, Engraver, Good, Order, Origin, Run, Site, Plot, Start, State, Tactic } from './types'
import { origins, policies, starts, talents, turns, version } from './data'
import { book, deposit, idle, person, requireThat, study, team } from './core'
import { engrave } from './keepsake'
import { sellHome } from './homes'
import { joinPool, pauseOrder } from './pool'
import { vow } from './vows'
import { personalDay } from './master'
import { newSeason, schoolSeed } from './new'
import { work, build, buy, finishing, fund, kitTo, outfit, specialize } from './town'
import { captain, commission, enlist, invite, form, heal, move, organize, promise, release, sign, tutor, riverParty } from './people'
import { openPlot, payPlot, reservePlot } from './plots'
import { freePlans } from './forecast'
import { specializeCrew } from './crews'
import { junction, longRoute, survey } from './maze'
import { rescue, signal } from './travel'
import { negotiate } from './rival'
import { agree } from './contracts'
import { reply } from './stories'
import { borrow, close, repay } from './season'

export const maxCommands=180
const num=(n:string)=>{
  requireThat(/^-?\d{1,4}$/.test(n),'Нужен целый номер.')
  return Number(n)
}
const owner=(s:string)=>s==='store'?null:num(s)
const validCommand=(c:string):boolean=>typeof c==='string'&&c.length<=92&&/^[a-zA-Z0-9.-]+$/.test(c)
function execute(s:State,cmd:Cmd){
  requireThat(!s.end&&s.t<turns,'Сезон окончен.')
  requireThat(validCommand(cmd),'Некорректное распоряжение.')
  const [op,a,b,c,...other]=cmd.split('.')
  const group=()=>{
    const g=team(s,num(a))
    requireThat(g&&!g.gone,'Этого отряда нет.')
    return g
  }
  switch(op){
  case 'counter':return negotiate(s,false)
  case 'reference':return negotiate(s,true)
  case 'plot':return reservePlot(s,a as Plot)
  case 'deed':{
    payPlot(s)
    if(openPlot(s)==='street'){
      const arrived=riverParty(s)
      if(arrived)freePlans(s,arrived.id)
    }
    return
  }
  case 'build':return build(s,a as Site)
  case 'refine':return finishing(s,a as Site)
  case 'fund':return fund(s,a as Site)
  case 'path':return specialize(s,a as Site,b as Choice)
  case 'home':
    sellHome(s,a as Address,num(b))
    work(s,'homes',4,0)
    return
  case 'pool':return joinPool(s,group(),b as Good)
  case 'pause':return pauseOrder(s,group())
  case 'buy':return buy(s,a as Good,owner(b))
  case 'equip':return kitTo(s,num(a),owner(b))
  case 'engrave':return engrave(s,num(a),b as Engraver,num(c))
  case 'armor':return outfit(s,num(a),b==='new')
  case 'day':return personalDay(s,a as Origin,num(b))
  case 'study':return study(s,a as Origin)
  case 'talent':{
    const talent=talents.find(x=>x.id===a)
    requireThat(talent&&!s.master.talent&&s.master.level>=3,'Начиная с III уровня выберите один особый приём.')
    s.master.talent=a
    return book(s,'office','up',talent.name,talent.note,'master')
  }
  case 'invite':return invite(s,num(a))
  case 'hire':return enlist(s,num(a))
  case 'move':return move(s,num(a),num(b))
  case 'form':return form(s,[a,b,c,...other].filter(x=>x!==undefined).map(num))
  case 'method':return specializeCrew(s,group(),b as Tactic)
  case 'lead':return captain(s,group(),num(b))
  case 'fire':return release(s,num(a))
  case 'focus':{
    const p=person(s,num(a)),n=num(b)
    requireThat(p&&['camp','hired'].includes(p.status)&&[0,1,2].includes(n),'Нельзя изменить обучение.')
    const g=s.teams.find(x=>x.members.includes(p.id)&&!x.gone)
    requireThat(!g||idle(g)&&g.type==='house','Только для своих людей на поверхности.')
    p.focus=n as Axis
    return
  }
  case 'tutor':return tutor(s,num(a),num(b) as Axis)
  case 'healer':return heal(s,num(a))
  case 'vow':return vow(s,num(a))
  case 'keep':return promise(s,num(a))
  case 'order':return organize(s,group(),num(b),c as Order)
  case 'via':{
    const g=group()
    const n=num(b)
    requireThat(g.type!=='free'&&idle(g),'Сейчас изменить подход нельзя.')
    requireThat(n===-1||junction(s,g.route,g.members.length).some(x=>x.id===n&&!x.closed),'Этот переход сейчас закрыт.')
    g.via=n
    return
  }
  case 'backup':{
    const g=group()
    requireThat(idle(g)&&g.type!=='free'&&longRoute(g.route),'Только для дальнего выхода по договору.')
    g.backup=!g.backup
    return
  }
  case 'offer':return commission(s,group(),num(b),c as Order)
  case 'sign':return sign(s,group())
  case 'signal':return signal(s,group(),num(b))
  case 'rescue':return rescue(s,group(),num(b))
  case 'survey':return survey(s,num(a))
  case 'weight':{
    requireThat(Object.hasOwn(policies,a),'Проверьте способ расчёта.')
    s.policy=a as State['policy']
    requireThat(s.cash>=deposit(s)||a==='normal','Не хватает денег на расчёт с искателями.')
    return
  }
  case 'agree':return agree(s,a)
  case 'reply':return reply(s,a,b)
  case 'loan':return borrow(s,num(a))
  case 'repay':return repay(s,num(a))
  default:throw new Error('Этот выпуск не понимает распоряжение.')
  }
}
// Actions are transactional. A rejected request must never charge a meeting or a coin.
export function act(s:State,cmd:Cmd){
  const next=structuredClone(s)
  execute(next,cmd)
  return next
}
export function finish(s:State){
  const next=structuredClone(s)
  close(next)
  return next
}
export function applyPlan(s:State,list:Cmd[]){
  requireThat(Array.isArray(list)&&list.length<=maxCommands,'Слишком много распоряжений в декаде.')
  const copy=structuredClone(s)
  for(const cmd of list)execute(copy,cmd)
  return copy
}
export function play(r:Run,includeDraft=true){
  let s=newSeason(r.start)
  for(const list of r.turns){
    s=applyPlan(s,list)
    close(s)
  }
  return includeDraft?applyPlan(s,r.draft):s
}
export const labelSafe = (raw:string)=>String(raw||'').trim().normalize('NFC').replace(/[^\p{L}\p{M}0-9 _'’.-]/gu,'').slice(0,32)
export function parseRun(raw:string,manualImport=false):Run{
  requireThat(raw.length<=300000,'Файл слишком велик.')
  const source:Run=JSON.parse(raw)
  requireThat(source?.version===version||manualImport&&source?.version===2,'Сохранение относится к другому выпуску.')
  const x:Start=source.start
  requireThat(x&&typeof x.origin==='string'&&typeof x.mode==='string'&&Object.hasOwn(origins,x.origin)&&Object.hasOwn(starts,x.mode)&&
    [8,9].includes(x.portrait)&&x.name&&x.name===labelSafe(x.name)&&x.seed&&x.seed===labelSafe(x.seed),'Повреждена запись о старшине.')
  const {name,seed,origin,mode,portrait}=x
  requireThat(Array.isArray(source.turns)&&source.turns.length<=turns,'Неизвестный срок партии.')
  const lists=[...source.turns,source.draft]
  for(const list of lists)requireThat(Array.isArray(list)&&list.length<=maxCommands&&list.every(validCommand),'Некорректная запись о действиях.')
  const slices=source.draftSlices
  if(slices!==undefined)requireThat(Array.isArray(slices)&&slices.length<=maxCommands&&
    slices.every(n=>Number.isSafeInteger(n)&&n>=1&&n<=maxCommands)&&
    slices.reduce((a,b)=>a+b,0)===source.draft.length,'Неправильные группы распоряжений.')
  const clean:Run={version,start:{name,seed,origin,mode,portrait},turns:source.turns,draft:source.draft}
  if(slices)clean.draftSlices=slices
  if(typeof source.story==='number'&&Number.isInteger(source.story)&&source.story>=0&&source.story<=3)clean.story=source.story
  const school=source.school
  if(source.version===version&&school&&seed===schoolSeed&&mode==='charter'&&origin==='ink'&&
    clean.story===undefined&&Array.isArray(school.marks)&&school.marks.length<=96&&
      school.marks.every(key=>typeof key==='string'&&/^[a-z0-9-]{1,28}$/.test(key))){
    clean.school={marks:[...new Set(school.marks)],folded:school.folded===true,off:school.off===true}
    const p=school.previous
    if(Array.isArray(p)&&p.length===4&&p.every(n=>Number.isSafeInteger(n)&&n>=0&&n<=100000))clean.school.previous=p
  }
  play(clean)
  return clean
}
