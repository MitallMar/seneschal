import type { Order, State, Three } from './types'
import { bond, book, practice, remember, person } from './core'

interface Thread {
  pair:[number,number]
  title:string
  need:number
  before:string
  after:string
  clash:Three
  bonus:Three
  when?:'wet'|'seek'|'crowd'|'deep'|'alarm'
}
export const ties:Thread[]=[
  {pair:[1,3],title:'Одна верёвка',need:1,before:'Сверяют узлы и знаки.',
    after:'Кирра доверяет Тахре свой конец. Вместе +1 к выносу.',clash:[0,0,0],bonus:[0,0,1]},
  {pair:[1,4],title:'Два свода',need:3,before:'Кирра и Дирр называют одну развилку разными именами. Путь −2.',
    after:'Оба названия записаны на полях. Начиная с IV яруса путь +1.',clash:[-2,0,0],bonus:[1,0,0],when:'deep'},
  {pair:[2,11],title:'Школа у печи',need:2,before:'Милен просится к Мелите в ученики. Они вместе делают первую печать.',
    after:'В мареве и под горячими сводами общая печать добавляет +1 к защите.',clash:[0,0,0],bonus:[0,1,0],when:'alarm'},
  {pair:[0,14],title:'Порука',need:2,before:'Радко объясняет Хардеку, почему старший выходит последним.',
    after:'В связке от пяти человек Хардек помогает Радко. Защита +1.',clash:[0,0,0],bonus:[0,1,0],when:'crowd'},
  {pair:[3,12],title:'Рывок и узел',need:2,before:'Ормак рвётся тащить в одиночку. Тахра не успевает выбрать слабину. Вынос −1.',
    after:'На мокром ходе Ормак тянет по знаку Тахры. Вынос +1.',clash:[0,0,-1],bonus:[0,0,1],when:'wet'},
  {pair:[12,14],title:'Кому держать щит',need:2,before:'Оба хотят первыми подставить плечо. Никто не следит за спиной. Защита −1.',
    after:'Ормак заслоняет Хардека, Хардек укрепляет проход. Защита +1.',clash:[0,-1,0],bonus:[0,1,0]},
  {pair:[1,13],title:'Чужая тропа',need:2,before:'Следопытка прячет свои заметки даже от проводницы. Путь −1.',
    after:'Теперь следопытка доверяет Кирре. В разведке замечают боковые ходы, путь +1.',clash:[-1,0,0],bonus:[1,0,0],when:'seek'}
]
export const threads=(ids:number[])=>ties.filter(x=>x.pair.every(id=>ids.includes(id)))
export const trained=(s:State,x:Thread)=>bond(s,...x.pair)>=x.need
export function teamwork(s:State,ids:number[],n=1){
  const before=threads(ids).filter(x=>!trained(s,x))
  practice(s,ids,n)
  for(const x of before)if(trained(s,x)){
    const msg=x.title+'. '+x.after
    for(const id of x.pair)remember(s,person(s,id),msg)
    book(s,'people','story',x.pair.map(id=>s.names[id]).join(' и ')+' · сработались',msg,'hero.'+x.pair[0])
  }
}
export function threadLines(s:State,ids:number[],order:Order,tier:number,climate:string,wet:boolean){
  return threads(ids).flatMap(x=>{
    const met=!x.when||x.when==='wet'&&wet||x.when==='seek'&&order==='seek'||x.when==='deep'&&tier>=4||
      x.when==='crowd'&&ids.length>=5||x.when==='alarm'&&['mist','fire'].includes(climate)
    const good=trained(s,x)
    if(good&&!met)return []
    const add=good?x.bonus:x.clash
    if(add.every(a=>a===0))return []
    const who=x.pair.map(id=>s.names[id]).join(' и ')
    return [{why:who+' · '+x.title,add}]
  })
}