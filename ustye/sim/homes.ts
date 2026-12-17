import type { Address, Home, Person, State } from './types'
import { book, idle, lit, meeting, meetLeft, merit, mood, party, person,
  remember, rep, requireThat } from './core'
import { levels } from './data'
import { inTown, pocket } from './wallets'
import { places } from './shops'

export const doors:Record<Address,{name:string;price:number;level:number;benefit:string;voice:string}>={
  orchard:{name:'Яблоневый двор',price:104,level:2,
    benefit:'В пристройке ещё две постели для приезжих.',
    voice:'У окна будет стоять скамья. Если в доме станет тесно, поставим во дворе ещё одну.'},
  shutters:{name:'Синие ставни',price:124,level:2,
    benefit:'В доме поселится ученик. Каждую декаду +2 опыта заведению, в которое вложился хозяин.',
    voice:'Здесь верстак, здесь постель. Ученик увидит рассвет, даже если ни разу не выйдет на улицу.'},
  oven:{name:'Большая печь',price:154,level:3,
    benefit:'Для одного тяжелораненого лечение на декаду короче. Начиная со следующей декады после травмы.',
    voice:'На лежанке поместятся двое. Тот, кто у стены, пусть спит. Ближний к краю подаст воды.'},
  lantern:{name:'Высокий фонарь',price:182,level:3,
    benefit:'Соседи по очереди стерегут фонарь у ворот. Сила поиска пропавших +2.',
    voice:'Вот здесь и зажжём. Когда поднимаешься в тумане, как раз на этом повороте теряешь дорогу.'}
}
export const addresses=Object.keys(doors) as Address[]
export const reserveMoney=20
export const owner=(s:State,k:Address)=>s.homes.find(x=>x.key===k)
export const byOwner=(s:State,id:number)=>s.homes.find(x=>x.who===id)
export const openHouse=(s:State,k:Address)=>{
  const x=owner(s,k)
  return x&&inTown(person(s,x.who))?x:undefined
}
export const privateBeds=(s:State)=>s.homes.filter(x=>['camp','hired'].includes(person(s,x.who).status)).length
export const spareBeds=(s:State)=>openHouse(s,'orchard')?2:0
export const searchLight=(s:State)=>openHouse(s,'lantern')?2:0
export function saleIssue(s:State,k:Address,p?:Person){
  const cfg=doors[k]
  if(owner(s,k))return 'У двора уже есть хозяин.'
  if(s.end)return 'Осень завершилась.'
  if(s.t<3)return 'Частные дворы продают с 1 октября.'
  if(lit(s,'homes')<cfg.level)return 'Понадобятся жилые дворы '+levels[cfg.level]+' ступени.'
  if(s.homes.some(x=>x.turn===s.t))return 'Писарь успевает оформить один дом в декаду.'
  if(!p?.stake||!inTown(p))return 'Только для вкладчика, который остался в стане.'
  if(byOwner(s,p.id))return 'Уже есть свой дом.'
  const g=party(s,p.id)
  if(g&&!idle(g)||p.injured)return 'Ждём возвращения и выписки.'
  if(p.debt)return 'Сначала нужна расписка об уплате долга.'
  if(p.mood<35)return 'Настроение ниже 35. Пока не хочет здесь жить.'
  if(p.money<cfg.price+reserveMoney)return 'До покупки не хватает '+(cfg.price+reserveMoney-p.money)+' мон.'
  if(!meetLeft(s))return 'Нужна ещё одна личная встреча.'
  return ''
}
export const buyers=(s:State,k:Address)=>s.folks.filter(p=>p.stake&&inTown(p)&&!byOwner(s,p.id))
  .sort((a,b)=>Number(!!saleIssue(s,k,a))-Number(!!saleIssue(s,k,b))||b.money-a.money||a.id-b.id)
export function sellHome(s:State,k:Address,id:number):Home{
  requireThat(Object.hasOwn(doors,k),'Нет такого двора.')
  const p=person(s,id)
  const issue=saleIssue(s,k,p)
  requireThat(!issue,issue)
  meeting(s)
  const {name,price}=doors[k]
  pocket(s,p,-price,'home')
  const home:Home={key:k,turn:s.t,who:id,price,help:[]}
  s.homes.push(home)
  mood(p,6)
  rep(s,'locals',3)
  merit(s,3,'town')
  remember(s,p,'Первый ключ от своего дома · '+name+'.')
  book(s,'town','story',s.names[id]+' · '+name,
    'За дом уплачено '+price+' личных монет. Освобождается место на постое. '+doors[k].benefit,'house.'+k)
  return home
}
export function activity(s:State,k:Address,text:string){
  const h=openHouse(s,k)
  if(!h)return
  h.help.push({turn:s.t,text})
}
export function student(s:State){
  const h=openHouse(s,'shutters')
  if(!h)return
  const site=person(s,h.who).stake?.site
  if(!site||lit(s,site)===5)return
  activity(s,'shutters','Ученик · '+places[site].n+' · до 2 опыта.')
  return site
}
