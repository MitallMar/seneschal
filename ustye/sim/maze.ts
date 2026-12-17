import type { Danger, Path, State, Three } from './types'
import { levels } from './data'
import { book, dice, did, lit, meeting, merit, pathLink, peak, requireThat, sample, spec, spend, stamp } from './core'
import { work } from './town'

export interface PlaceBelow {
  id:number
  name:string
  tier:number
  parent:number[]
  text:string
  at:[number,number]
  need:Three
  price:number
  stock:string
  weather:string[]
}
export const atlas:PlaceBelow[]=[
 {id:0,name:'Уступ',tier:1,parent:[],at:[17,15],need:[2,2,2],price:100,stock:'Мелкая крошка',
  text:'Старые фонари ещё полны масла. Под лестницей можно выбрать крошку и выучить сигналы.',weather:['calm']},
 {id:1,name:'Колесо',tier:2,parent:[0],at:[51,16],need:[4,3,4],price:150,stock:'Медная корка',
  text:'Колесо стояло два века. Теперь по утрам на его лопастях мокрая глина.',weather:['calm','dew']},
 {id:2,name:'Мшистый сад',tier:3,parent:[1],at:[18,39],need:[5,5,5],price:250,stock:'Лечебный мох',
  text:'Если идти босиком, мох зашивает мелкие порезы. В мешке он греется и портится от воды.',weather:['dew','mist','lost','calm']},
 {id:3,name:'Упавший колокол',tier:3,parent:[1],at:[76,37],need:[6,5,4],price:250,stock:'Звонкая руда',
  text:'Достаточно звякнуть застёжкой, чтобы старый колокол отозвался в соседней галерее.',weather:['ring','turn','calm','crack']},
 {id:4,name:'Своды',tier:4,parent:[2,3],at:[46,59],need:[7,7,6],price:350,stock:'Синие кристаллы',
  text:'У каждой каменной арки два отражения в воде. Правильный ход ведёт к тому, что запаздывает.',weather:['turn','dew','crack','mist','lost']},
 {id:5,name:'Горны',tier:5,parent:[4],at:[15,80],need:[8,9,8],price:750,stock:'Жаровой камень',
  text:'В горнах нет огня. Железо всё равно плавится. До ближайшей стоянки раненых несут на себе.',weather:['fire','crack','mist','turn']},
 {id:6,name:'Быстрая протока',tier:5,parent:[4],at:[89,11],need:[9,7,9],price:700,stock:'Восковые гнёзда',
  text:'По стене вода бежит вверх. Вчерашние следы тянутся в обратную сторону. Вход ищут по засохшим брызгам.',weather:['rise','lost','turn','dew']},
 {id:7,name:'Белая дверь',tier:6,parent:[5,6],at:[82,80],need:[10,10,10],price:1050,stock:'Сердцевины',
  text:'У двери на берегу озера знакомый скол. Всё остальное, вплоть до того, с какой стороны озеро, переменчиво.',weather:['rise','turn','mist','night','fire','crack']}
]
export const siteName = (id:number)=>levels[atlas[id].tier]+' · '+atlas[id].name
export const longRoute = (id:number)=>atlas[id].tier>4
export const waitTime = (id:number)=>longRoute(id)?2:1
export const nextPlaces = (id:number)=>atlas.filter(a=>a.parent.includes(id))
export type Condition = {name:string; mod:Three; detail:string; chip:string; wet?:boolean}
export const weather:Record<string,Condition>={
  calm:{name:'Тихий ход',mod:[0,0,0],detail:'Чёрные метки на месте.',chip:'quiet'},
  dew:{name:'Сочится вода',mod:[0,0,1],detail:'Тюки тяжелеют. Чехлы сохранят часть товара.',chip:'soak',wet:true},
  mist:{name:'Марево',mod:[0,2,0],detail:'Вязкий воздух садится на печати.',chip:'spore'},
  turn:{name:'Сдвиг свода',mod:[2,0,0],detail:'Два хода поменялись местами.',chip:'fold'},
  crack:{name:'Осыпь',mod:[0,0,2],detail:'Узкий лаз. Поднимать груз придётся по частям.',chip:'rope'},
  lost:{name:'Смыты метки',mod:[1,0,1],detail:'Следы под водой, груз скользит.',chip:'drift',wet:true},
  ring:{name:'Гул',mod:[1,1,0],detail:'На шум идут обитатели.',chip:'hunt'},
  fire:{name:'Удушливый жар',mod:[0,2,1],detail:'Нужны обереги и смена у носилок.',chip:'steam'},
  rise:{name:'Водяной столб',mod:[1,0,2],detail:'Водой залило нижнюю ступень. Течение бьёт вверх.',chip:'surge',wet:true},
  night:{name:'Погасли светочи',mod:[2,2,0],detail:'Дверь на месте. Всё поблизости накрыло тьмой.',chip:'hollow'}
}

const hazard=(code:string,name:string,text:string,mod:Three,loot=0,clue=''):Danger=>({code,name,text,mod,loot,clue})
export const cards:Record<string,Danger>={
  quiet:hazard('quiet','Тишина','Шли по зарубкам. Ни одна ступень не подвела.',[0,0,0]),
  find:hazard('find','Вскрылась жила','Свежая жила прямо под ногами. Успели снять верхнюю корку.',[0,0,0],100),
  small:hazard('small','Тёплый обломок','Под камнем нашли кусок с хорошей сердцевиной.',[0,0,0],50),
  track:hazard('track','Чужая стоянка','На краю сухой полки уцелела стрелка. Кто-то ходил здесь раньше.',[1,0,0],0,'Отметка годится для свода.'),
  bend:hazard('bend','Слепой поворот','За знакомым косяком забыли оставить пол. Пришлось искать переход.',[-1,0,0]),
  wet:hazard('wet','Ржавая пыль','Оберег почернел раньше времени.',[0,-1,0]),
  mud:hazard('mud','Сырая ступень','Верёвка напиталась водой. На подъёме взялись за неё всем отрядом.',[0,0,-1]),
  fold:hazard('fold','Замкнутое кольцо','После часа ходьбы нашли свежие следы своей же связки.',[-3,0,0],0,'Старую развилку надо снять с листа.'),
  spore:hazard('spore','Серая взвесь','На лице каждого отразилось чужое лицо. Защитная печать просела.',[0,-3,0],0,'Марево усиливает тягу.'),
  rope:hazard('rope','Лопнула скоба','Большая скоба в стене вышла вместе с куском камня. Повисли на запасе.',[0,0,-3],0,'Оснастка изнашивается быстрее.'),
  drift:hazard('drift','Ход уходит','Знак смыло прямо на глазах. Под ногой течёт камень.',[-2,0,-2]),
  hunt:hazard('hunt','На звук шагов','Из щелей на свет вышли слепые твари. Клинок застрял в панцире.',[-1,-2,0]),
  soak:hazard('soak','Промокшие тюки','Вода сочится через нитки. Спасти дорогой верхний слой помогут чехлы.',[0,0,-1],-50),
  steam:hazard('steam','Горячий выдох','Горн выдохнул в ход. Груз приходится держать на весу.',[0,-3,-1]),
  surge:hazard('surge','Вода встала стеной','Озеро за один вдох поднялось до арки. Ровный вчерашний ход стал колодцем.',[-1,0,-4]),
  hollow:hazard('hollow','Вторая дверь','У берега стоят две двери. На обеих знакомый скол. Голоса зовут в разные стороны.',[-3,-2,0],0,'Даже чернилам здесь нельзя доверять целиком.'),
  answer:hazard('answer','Озеро зовёт по имени','Из-под двери потянуло теплом родной печи. Один из людей шагнул к голосу.',[0,-4,0],0,'Тяга глубины +2.'),
  bell:hazard('bell','Шесть ударов','По воде прошли шесть ударов. Следы остались на потолке. До двери шли по звуку.',[-4,0,-1]),
  air:hazard('air','Серебряное дно','Вода ушла, открыв дорогие наросты. Взяли сколько смогли.',[0,0,-1],150),
  flood:hazard('flood','Лёгкая ноша','Пока камень под водой, у него нет веса. Крутой подъём внезапно стал тяжелее.',[0,0,-2],50)
}
export function tide(s:State,t=s.t){
  if(t===0)return 'low'
  if(t===3||t===6)return 'rush'
  const r=dice(s,'tide',6,t)
  return ['low','low','high','high','high','rush'][r]
}
export const tideText:Record<string,string>={low:'Тихая вода',high:'Вода прибывает',rush:'Сильный сдвиг'}
export function canMove(s:State,p:Path,t=s.t){
  if(t<1||p.id===0||p.anchor>=t)return false
  if(p.id===1)return t%4===0
  if(p.id===7||tide(s,t)==='rush')return true
  return t-p.since>=2||dice(s,'move'+p.id,100,t)<(p.id>=5?45:18)
}
export const drawWeather = (s:State,p:Path,t=s.t)=>sample(s,'local'+p.id,atlas[p.id].weather.filter(w=>w!==p.weather),t)
export const validity = (s:State)=>1+Number(lit(s,'office')>=3)+Number(spec(s,'office'))+Number(peak(s,'office'))
export const fresh = (s:State,p:Path)=>p.seen>=0&&s.t-p.seen<=validity(s)&&p.seen>=p.since
export function news(s:State,p:Path){
  if(fresh(s,p))return 'Свежий лист'
  if(p.seen<0)return 'Со слов'
  return p.seen<p.since?'Ход сдвинулся':'Запись стара'
}

export function preparePaths(s:State):Path[]{
  return atlas.map(v=>{
    const checked=v.id<=1||s.start.origin==='ink'&&v.id===2
    const w=v.id<=1?'calm':sample(s,'start'+v.id,v.weather)
    return {id:v.id,reveal:v.id<=3, permanent:v.id<=1,reports:0, seen:checked?0:-1,
      richness:3,weather:w,since:0,witness:checked?'Старый свод':'',traced:-1,rescue:0,
      sign:weather[w].name,anchor:-1,runs:0,shifted:0}
  })
}
export function remake(s:State){
  s.weather=tide(s)
  for(const p of s.routes){
    if(p.traced<s.t-1)p.richness=Math.min(3,p.richness+1)
    if(!canMove(s,p))continue
    const before=weather[p.weather].name
    p.weather=drawWeather(s,p)
    p.since=s.t
    p.shifted++
    p.sign=weather[p.weather].name
    if(p.reveal&&(p.seen>=0||s.teams.some(g=>g.active?.route===p.id))){
      book(s,'road','note',siteName(p.id)+' · смена хода',before+' → '+p.sign+'. '+(p.permanent?'Ориентир на месте. ':'')+
        weather[p.weather].detail,pathLink(p.id))
    }
  }
}
export function reveal(s:State,id:number,why:string){
  const p=s.routes[id]
  if(!p||p.reveal)return
  p.reveal=true
  s.latest=id
  merit(s,3,'road')
  book(s,'road','up','Новый ход · '+siteName(id),why+' '+atlas[id].text,pathLink(id))
}
export function annotate(s:State,id:number,who:string,secure=false){
  const p=s.routes[id]
  p.witness=who
  p.seen=s.t
  p.reports++
  const was=p.permanent
  if(secure||p.reports>=2&&p.runs>0)p.permanent=true
  if(!was&&p.permanent){
    merit(s,2,'road')
    book(s,'road','up',siteName(id)+' · чернила','Сюда можно вернуться по постоянному ориентиру. Сами подходы всё ещё меняются.',pathLink(id))
  }
}
export const surveyFee = (s:State)=>s.master.ink>=2&&!did(s,'mapFree')?0:5
export function survey(s:State,id:number){
  const p=s.routes[id]
  requireThat(p?.reveal,'Проверять можно только известное место.')
  requireThat(!did(s,'map'+id),'Этот лист уже проверен.')
  const cost=surveyFee(s)
  if(cost)meeting(s)
  else stamp(s,'mapFree')
  spend(s,cost,'contract','Сверка · '+siteName(id))
  stamp(s,'map'+id)
  annotate(s,id,'Хранитель карт')
  work(s,'office',2,cost)
  merit(s,cost?1:0,'road')
  book(s,'road','note',siteName(id)+' · свежие сведения','Проверили путь и сверили признаки сдвига. Можно точнее подготовиться.',pathLink(id))
}
export const deckFor = (id:number,w:string,charted:boolean,rush:boolean)=>{
  let pile:string[]
  const k=weather[w].chip
  if(id===0)pile=['quiet','quiet','quiet','quiet','track','quiet','small','bend','mud','quiet']
  else if(id===1)pile=['quiet','quiet','quiet','quiet','small','track','bend','wet','mud',k]
  else if(id<4)pile=['quiet','quiet','small','track','bend','wet','mud','soak',k,charted?'quiet':id===2?'spore':'hunt']
  else if(id===4)pile=['quiet','track','find','mud','wet','bend',k,'rope','hunt',charted?'small':'fold']
  else if(id===5)pile=['quiet','find','wet','track','rope','steam','hunt','fire'===w?'steam':'bend',k,charted?'small':'fold']
  else if(id===6)pile=['quiet','air','track','soak','flood','drift','rope','bend',k,charted?'small':'surge']
  else pile=['air','track','answer','bell','surge','hollow','flood','spore',k,charted?'quiet':'rope']
  if(rush&&id>=2)pile[1]=id===7?'hollow':k
  return pile.map(t=>cards[t])
}

export const approachNames:Record<number,string>={
  2:'Тропа травников',3:'Шахтный мост',5:'Холодный горн',6:'Сухая полка'
}
export interface Approach {
  id:number
  label:string
  state:string
  description:string
  closed:boolean
  turns:boolean
  extra:Three
  bonus:number
  safety:number
}
// Junctions change on an independent four-step cycle keyed to actual displacements.
// A remembered landmark survives them. A familiar access path may still close.
export function junction(s:State,route:number,size:number):Approach[]{
  const w=s.routes[route]
  const parents=atlas[route].parent
  if(parents.length!==2)return []
  const index=(w.shifted+dice(s,'fork'+route,4,0))%4
  const forward=(index+1)%4
  const moving=route===7&&canMove(s,w,s.t+1)
  return parents.map((id,i)=>{
    const trail=s.routes[id]
    const open=trail.reveal
    const blocked=index===i*2+1&&parents.every(x=>s.routes[x].reveal)
    const tight=index===i*2&&size>4
    const closed=!open||blocked
    const change=!closed&&moving&&forward===i*2+1
    const extra:Three=id===2?[0,-1,1]:id===3?[-1,1,0]:id===5?[-1,1,-1]:[0,-2,1]
    if(tight)extra[2]+=2
    const bonus=Number(trail.permanent)+Number(fresh(s,trail)&&trail.runs>0)
    const state=!open?'Скрыт':blocked?'Завален':change?'Сменится к выходу':tight?'Тесно':'Открыт'
    const description=!open?'У нас пока нет подходящего листа.':blocked?'Свод закрыл переход. До следующего сдвига придётся идти в обход.':
      [id===2?'Мокро, но хороший воздух.':id===3?'Короткий путь на звон.':id===5?'Перила целы. До сих пор жарко.':'Своды промыты. Вода уже по пояс.',
        tight?'Больше четырёх человек приходится страховать по одному.':'',change?'На обратном пути придётся искать обход.':''].filter(Boolean).join(' ')
    const safety=bonus-(extra[0]+extra[1]+extra[2])-(change?3:0)
    return {id,label:approachNames[id],state,closed,turns:change,extra,description,bonus,safety}
  })
}
