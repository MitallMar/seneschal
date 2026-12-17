import type { Choice, Good, Person, Relic, Site, State, Team, Three, Work } from './types'
import { privateBeds, spareBeds, byOwner, student, activity } from './homes'
import { pocket } from './wallets'
import { helper } from './heritage'
import { levels, parts } from './data'
import { finds, technique, craftLesson } from './finds'
import { landRank, openAny, usePlot } from './plots'
import { places, qualityName, sites, wares, xpWork } from './shops'
import { book, cash, crews, did, effect, gear, has, idle, lit, meeting, merit, minmax, onBooks, party,
  peak, person, pressure, rep, requireThat, spec, spend, stamp, sum, team } from './core'

export const isMaker = (id:Site)=>['forge','lab','loom'].includes(id)
export function newStreet():Record<Site,Work>{
  return Object.fromEntries(sites.map(id=>[id,{
    id, level:places[id].build===0||id==='forge'?1:0, xp:0, jobs:0, used:0,
    helped:0, served:0, earned:0,refining:false,path:'none',path2:'none',began:-1,promoted:-1
  }])) as Record<Site,Work>
}
export const townSize = (s:State)=>sum(sites.map(id=>lit(s,id)))
export const siteLink = (id:Site)=>'site.'+id
export const buildPrice = (s:State,id:Site)=>Math.max(4,places[id].build-2*s.master.craft-(s.trust.locals>=65?2:0))
export const boostPrice = (s:State,id:Site)=>Math.max(3,5+2*lit(s,id)-2*s.master.craft)
export const roomCount = (s:State)=>privateBeds(s)+spareBeds(s)+4+(landRank(s,'street')?6:0)+2*lit(s,'inn')+2*lit(s,'homes')+
  (spec(s,'inn',2)?4:0)+(spec(s,'homes')?4:0)+effect(s,'lodging')-effect(s,'blocked')-effect(s,'ward')
export const headcount = (s:State)=>onBooks(s).length
export const shortage = (s:State)=>Math.max(0,headcount(s)-roomCount(s))
export const siteCost = (s:State)=>sum(sites.map(id=>places[id].build&&lit(s,id)?1:0))
// Only the next shift gets paid at the new rate. A local investor pays for
// one place in their own establishment while they still live at the crossing.
export function staff(s:State,id:Site){
  const n=lit(s,id)
  const base=n<3?0:n===3?2:3
  const living=s.folks.filter(p=>p.stake?.site===id&&['hired','camp','retired'].includes(p.status))
  const relief=Math.min(base,living.length)
  return {base,relief,cost:base-relief}
}
export const winterCost=(s:State)=>s.trust.lord>=55?2:s.trust.lord>=35?5:9
export function payroll(s:State){
  const groups=Math.max(0,crews(s).filter(a=>a.type!=='free').length-1)*2
  const turn=s.t>=6?winterCost(s):0
  const expansion=sites.map(id=>({id,...staff(s,id)}))
  const crew=sum(expansion.map(x=>x.cost))
  const saved=sum(expansion.map(x=>x.relief))
  const board=openAny(s)?3:0,aid=peak(s,'homes',2)?3:0,fee=effect(s,'retainer')
  const base=pressure(s).start,places=siteCost(s)
  const total=base+places+groups+board+turn+crew-aid+fee
  return {total,groups,turn,expansion,crew,saved,board,aid,fee,base,places}
}
export const upkeep=(s:State)=>payroll(s).total
export const cap = (s:State,id:Site)=>lit(s,id)===0?0:1+Math.floor((lit(s,id)-1)/2)+
  (s.master.craft>=4?1:0)+(peak(s,id,2)&&['forge','loom'].includes(id)?2:0)
export const vacancy = (s:State,id:Site)=>cap(s,id)-s.street[id].used
export const soon = (w:Work)=>w.level>=4&&w.path2==='none'&&w.path!=='none'?2:w.level>=2&&w.path==='none'?1:0
export const recommend = (w:Work)=>w.path==='none'?places[w.id].branches:places[w.id].mastery

// XP is earned from services. Owners run their own business and keep their receipts.
// The chapter records only actual tolls and service income in its own ledger.
export function work(s:State,id:Site,xp:number,value=0,visitors=1){
  const w=s.street[id]
  if(!w.level||xp<=0)return
  w.jobs++
  w.served+=visitors
  w.earned+=value
  if(w.level>=5)return
  w.xp+=xp
  while(w.level<5&&w.xp>=xpWork[w.level]){
    w.xp-=xpWork[w.level]
    w.level++
    if(w.level===5)w.xp=0
    w.promoted=s.t
    rep(s,'locals',1)
    merit(s,2,'craft')
    const msg=soon(w)?'Хозяева ждут решения о специализации.':isMaker(id)?'Доступны вещи лучшего качества.':'Новое умение уже работает.'
    const hand=helper(id)
    const news=hand<0?'':w.level===2?' '+s.names[hand]+' приходит учиться.':w.level===3?' '+s.names[hand]+' берёт вторую смену. Ещё одно место для заказа.':''
    book(s,'town','up',places[id].n+' · ступень '+levels[w.level],msg+news,siteLink(id))
  }
}
export function build(s:State,id:Site,grant=0,personal=true){
  const w=s.street[id]
  requireThat(w&&w.level===0,'Это место уже работает.')
  const n=places[id].n
  if(personal)meeting(s)
  spend(s,Math.max(0,buildPrice(s,id)-grant),'grant','Открытие · '+n)
  w.level=1
  w.began=s.t
  w.promoted=s.t
  if(peak(s,'homes'))work(s,id,4,0,0)
  const received=s.tales.filter(x=>x.found?.success&&x.found.reply===5&&finds[x.found.find].workshop===id).length
  if(received)work(s,id,craftLesson*received,0,0)
  if(id==='lab'&&has(s,'request0')==='moss'&&has(s,'paid0')==='win')work(s,id,5,0,0)
  rep(s,'locals',4)
  merit(s,3,'town')
  book(s,'town','up',n+' открывает двери',places[id].detail,siteLink(id))
}
export function fund(s:State,id:Site){
  const w=s.street[id]
  requireThat(w&&w.level>0&&w.level<5,'Можно поддержать действующее заведение до V ступени.')
  requireThat(!did(s,'boost'+id),'На эту декаду им уже нашли наставника.')
  meeting(s)
  const price=boostPrice(s,id)
  spend(s,price,'grant','Наставник · '+places[id].n)
  stamp(s,'boost'+id)
  w.helped++
  work(s,id,4,price,0)
  merit(s,1,'craft')
  book(s,'town','up',places[id].n+' · занятие с мастером','Заведение получило 4 опыта.',siteLink(id))
}
export function specialize(s:State,id:Site,which:Choice){
  const w=s.street[id]
  requireThat(w&&soon(w)&&['one','two'].includes(which),'Мастера ещё не готовы выбрать новое направление.')
  const [name,effect]=recommend(w)[which==='one'?0:1]
  if(soon(w)===1)w.path=which
  else w.path2=which
  book(s,'town','up',places[id].n+' · '+name,effect,siteLink(id))
}
export function supply(s:State,g:Good){
  const site=parts[g],home=lit(s,site)>0
  const w=wares[g]
  const lesson=home?technique(s,site):''
  const quality=home?Math.min(6,lit(s,site)+Number(spec(s,site,w.branch))+Number(!!lesson)):1
  const max=home?w.max+Number(!!lesson)+Math.floor((quality-1)/2)+(s.master.craft>=3?1:0)+(peak(s,site)?site==='lab'?1:2:0):Math.max(1,w.max-1)
  const price=home?w.base+Math.max(0,quality-2):w.base+5
  const reason=home?vacancy(s,site)<=0?'Больше заказов до следующей декады не примут.':'':did(s,'cart')?'Подвода с переправы уже занята.':''
  return {site,home,quality,max,price,reason,lesson}
}
export const bonusFor = (x:{quality:number;good:Good})=>
  wares[x.good].mod.map(v=>v*(1+Math.floor(x.quality/2))) as Three
export const itemName = (x:Relic)=>wares[x.good].n+' · '+qualityName[x.quality].toLowerCase()
export const fits = (s:State,g:Team,good:Good,id=-1)=>{
  if(!idle(g))return 'Отряда нет во дворе.'
  if(g.type==='free')return 'С собой берут только своё. Предложите договор.'
  const carrying=gear(s,g).filter(x=>x.id!==id)
  if(carrying.length>=3)return 'Три места заняты. Верните одну вещь в кладовую.'
  if(carrying.some(x=>x.good===good))return 'Этот предмет уже есть.'
  return ''
}
export function give(s:State,good:Good,quality:number,max:number,owner:number|null,source:string):Relic{
  const r={id:++s.serial,good,quality,left:max,max,owner,made:s.t,source}
  s.kit.push(r)
  return r
}
export function kitTo(s:State,id:number,who:number|null){
  const x=s.kit.find(a=>a.id===id)
  requireThat(x&&x.left>0,'Вещь изношена.')
  requireThat(!x.shared,'Вещь куплена вскладчину и принадлежит отряду.')
  requireThat(x.owner===null||idle(team(s,x.owner)),'Вещь унесли в глубину.')
  requireThat(who===null||team(s,who),'Не указан отряд.')
  const issue=who===null?'':fits(s,team(s,who),x.good,x.id)
  requireThat(!issue,issue)
  x.owner=who
}
export function buy(s:State,good:Good,owner:number|null){
  requireThat(Object.hasOwn(wares,good),'Проверьте вид заказа.')
  const a=supply(s,good)
  requireThat(!a.reason,a.reason)
  if(owner!==null){
    const g=team(s,owner)
    requireThat(g,'Отряд не найден.')
    const issue=fits(s,g,good)
    requireThat(!issue,issue)
  }
  spend(s,a.price,'kit',wares[good].n)
  makeKit(s,good,owner,a)
}
// Called only after capacity, ownership and payment have been settled.
export function makeKit(s:State,good:Good,owner:number|null,a:ReturnType<typeof supply>,shared=false){
  const maker=s.street[a.site].used>0&&lit(s,a.site)>=3?helper(a.site):places[a.site].face
  const x=give(s,good,a.quality,a.max,owner,a.home?places[a.site].n+' · '+s.names[maker]+(a.lesson?' · '+a.lesson:''):'Привоз с переправы')
  if(shared)x.shared=true
  if(a.home){
    s.street[a.site].used++
    work(s,a.site,3+(s.master.craft>=2?1:0),a.price)
  }else stamp(s,'cart')
  if(!shared)book(s,'town','note',wares[good].n+' · '+levels[a.quality],x.source+' → '+(owner===null?'кладовая':team(s,owner).name)+' на '+a.max+' вых.','stock')
  return x
}
export function returnKit(s:State,g:Team){
  s.kit=s.kit.filter(x=>x.owner!==g.id||!x.shared)
  for(const x of s.kit)if(x.owner===g.id)x.owner=null
}

export const smithGrade = (s:State)=>Math.min(6,1+lit(s,'forge'))
export const maintenance = (p:Person)=>2+p.craft
export const upgradePrice = (p:Person)=>5+3*p.craft
export const repairing = (s:State,p:Person)=>p.craft>=smithGrade(s)
export function outfit(s:State,id:number,upgrade:boolean){
  const p=person(s,id)
  const g=party(s,id)
  requireThat(p&&['camp','hired'].includes(p.status)&&(!g||idle(g)),'Искателя сейчас нет в стане.')
  requireThat(g?.type!=='free','Вольные сами следят за состоянием личных вещей.')
  requireThat(vacancy(s,'forge')>0,'У кузнеца до конца декады все места заняты.')
  if(upgrade)requireThat(!repairing(s,p),'Мастер пока не может улучшить эти доспехи.')
  else requireThat(p.condition<5,'Личное снаряжение исправно.')
  const charge=upgrade?upgradePrice(p):maintenance(p)
  spend(s,charge,'kit',(upgrade?'Новый комплект · ':'Ремонт · ')+s.names[id])
  s.street.forge.used++
  if(upgrade)p.craft++
  p.condition=5
  p.mood=minmax(p.mood+(upgrade?6:2),0,100)
  work(s,'forge',3+(s.master.craft>=2?1:0),charge)
  book(s,'people','up',s.names[id]+' · личный комплект '+levels[p.craft],
    upgrade?'Кузня подогнала новый комплект.':'Снаряжение полностью исправно.','hero.'+id)
}
// Private commissions have their own working time. The owner can do one per level after
// closing the public counter. A person's wallet is distinct from the office balance.
export function privateSmith(s:State){
  let slots=lit(s,'forge')+1
  const queue=onBooks(s).filter(a=>!party(s,a.id)?.active&&!party(s,a.id)?.missing)
    .sort((a,b)=>a.condition-b.condition||b.tours-a.tours||a.id-b.id)
  for(const p of queue){
    if(!slots)break
    const repair=p.condition<=2
    const upgrade=!repair&&p.craft<Math.min(p.level+1,smithGrade(s))&&p.money>=upgradePrice(p)+10
    const fee=upgrade?upgradePrice(p):maintenance(p)
    if((!repair&&!upgrade)||p.money<fee)continue
    slots--
    pocket(s,p,-fee,upgrade?'upgrade':'repair')
    if(upgrade)p.craft++
    p.condition=5
    work(s,'forge',1,fee)
    book(s,'people','note',s.names[p.id]+' · кузня за свой счёт',
      (upgrade?'Новый личный комплект '+levels[p.craft]:'Починка до полного состояния')+' за '+fee+' мон.','hero.'+p.id)
  }
}
export function attend(s:State){
  const people=onBooks(s)
  const guests=people.filter(p=>!party(s,p.id)?.active&&!party(s,p.id)?.missing)
  const boarders=guests.filter(p=>!byOwner(s,p.id))
  const owners=guests.filter(p=>byOwner(s,p.id))
  const room=roomCount(s)-privateBeds(s)
  const count=Math.max(0,Math.min(boarders.length,room))
  usePlot(s,count+owners.length)
  if(spareBeds(s)&&count>room-2)activity(s,'orchard','Гостей в пристройке · '+(count-room+2)+'.')
  let rest=0,stays=0
  for(const p of [...boarders.slice(0,room),...owners]){
    const rent=byOwner(s,p.id)?0:Math.min(2,p.money)
    pocket(s,p,-rent,'bed')
    stays+=rent
    if(p.fatigue>0&&lit(s,'bath')&&p.money>=1){pocket(s,p,-1,'bath');rest++}
  }
  const apprentice=student(s)
  if(apprentice)work(s,apprentice,2,0,1)
  if(count>0)work(s,'inn',Math.min(3,Math.ceil(count/4)),stays,count)
  const renters=Math.min(people.length,2*lit(s,'homes'))
  if(renters>0)work(s,'homes',renters>=4?2:1,0,renters)
  if(rest)work(s,'bath',Math.min(4,rest),rest,rest)
  if(spec(s,'bath',2)&&rest)rep(s,'free',1)
  if(peak(s,'office',2)&&s.debt>0)s.debt=Math.max(0,s.debt-2)
  if(lit(s,'clinic')&&guests.some(p=>p.injured||p.pull>1))work(s,'clinic',2,0)
  // Only the family's agreed contribution reaches the chapter's till.
  const rent=Math.min(stays,Math.floor(count/3))
  cash(s,rent,'service','Доля семейного двора')
  if(shortage(s)>0)rep(s,'locals',-2)
  else if(count>=4)rep(s,'locals',1)
}

// A small town can earn the guild's share by finishing shallow goods on site.
// Raw output saturates its own market. A manufactured shipment uses one available
// workshop counter and costs more in subsidies than the chapter earns back directly.
export const refinery:Partial<Record<Site,{label:string;at:number[]}>>={
  forge:{label:'Литьё · II и Колокол',at:[1,3]},
  lab:{label:'Вытяжка · Мшистый сад',at:[2]},
  loom:{label:'Сортировка · Уступ, Сад и Своды',at:[0,2,4]}
}
export function batch(s:State,site:Site){
  const n=lit(s,site)-1
  const pro=refinery[site]
  if(n<1||!pro)return
  return {site,label:pro.label,at:pro.at,value:50*n,cost:3+6*n,free:vacancy(s,site),active:s.street[site].refining}
}
export function finishing(s:State,site:Site){
  requireThat(s.street[site]&&batch(s,site),'Доводку товара открывают мастерские со II ступени.')
  s.street[site].refining=!s.street[site].refining
}
