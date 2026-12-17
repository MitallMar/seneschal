import type { State, Tale } from './types'
import { book, cash, has, lit, meeting, merit, onBooks, rep, requireThat, sum } from './core'
import { completed } from './forecast'
import { roomCount, townSize, work } from './town'

export interface Request {
  id:string
  month:number
  face:number
  title:string
  description:string
  check:string
  count:(s:State,t:Tale[])=>number
  goal:number
  price:number
  penalty:number
  extra:string
}
export const requests:Request[]=[
  {id:'moss',month:0,face:22,title:'Сухой мох',description:'«Нужны два свежих среза с разных выходов. Первый пойдёт в настой, второй попробую развести у вас в саду».',
    check:'Возвраты из Мшистого сада с добычей',count:(_s,t)=>t.filter(x=>x.route===2&&x.gross).length,
    goal:2,price:16,penalty:5,extra:'Алхимики +5 опыта. Если лавки нет, заготовки сохранятся до открытия.'},
  {id:'bell',month:0,face:15,title:'Металл для скоб',description:'«Ход за Колоколом пустой. Но там так и лежат створки старого затвора. Дай мне их на переплавку».',
    check:'Заработок от Колокола',count:(_s,t)=>sum(t.filter(x=>x.route===3).map(x=>x.gross)),
    goal:350,price:18,penalty:6,extra:'Кузня +5 опыта.'},
  {id:'bed',month:0,face:23,title:'Открыть постой',description:'«Если по вечерам в комнатах будет шумно, я уговорю и соседей пустить ходоков на зиму».',
    check:'Человек на постое при достатке мест',count:(s)=>lit(s,'homes')+lit(s,'inn')>=3?Math.min(roomCount(s),onBooks(s).length):0,
    goal:8,price:11,penalty:4,extra:'Нужны также жилые дворы или постоялый двор II. Жители +6 доверия.'},
  {id:'survey',month:1,face:6,title:'Карта для чистильщиков',description:'«Обход ищем со стороны пострадавшего. Обычный лист с тем, как спуститься, не поможет».',
    check:'Разведки на разных участках III–VI',count:(_s,t)=>new Set(t.filter(x=>x.order==='seek'&&x.route>=2).map(x=>x.route)).size,
    goal:2,price:26,penalty:7,extra:'Гильдейский двор +6 опыта.'},
  {id:'load',month:1,face:20,title:'Две гружёные барки',description:'«Я помню ваши весы. Готов взяться хоть за обломки, лишь бы не ушла порожняя барка».',
    check:'Общая стоимость успешных поставок',count:(_s,t)=>sum(t.map(x=>x.gross)),
    goal:1650,price:21,penalty:7,extra:'Торг +6 опыта.'},
  {id:'veteran',month:1,face:0,title:'Дать дорогу молодым',description:'«Мне бы к весне хоть одну смену с опытом. Пускай попробуют дойти до Сводов сами».',
    check:'Разных отрядов вернулось с IV и ниже',count:(_s,t)=>new Set(t.filter(x=>x.route>=4).map(x=>x.team)).size,
    goal:2,price:28,penalty:9,extra:'Искатели +8 доверия.'},
  {id:'white',month:2,face:4,title:'Оттиск у озера',description:'«Мы увидим, тот ли это ход, если снимете пробу с самого косяка. Там есть зарубки прежнего двора».',
    check:'Успешный выход с VI',count:(_s,t)=>t.filter(x=>x.route===7).length,
    goal:1,price:38,penalty:12,extra:'Головной двор +10 доверия.'},
  {id:'village',month:2,face:7,title:'Улица мастеров',description:'«Здесь есть кому работать зимой. Дай нам доказать это покупателям до ледостава».',
    check:'Сумма ступеней заведений',count:s=>townSize(s),goal:25,price:24,penalty:9,extra:'Жители +10 доверия.'},
  {id:'teams',month:2,face:21,title:'Три старших',description:'«Хочу знать, что, если старикам надоест, на торге всё равно будет работа».',
    check:'Разные отряды с III и ниже',count:(_s,t)=>new Set(t.filter(x=>x.route>=2).map(x=>x.team)).size,
    goal:3,price:26,penalty:8,extra:'Владетель +8 доверия.'}
]
export const currentRequest=(s:State,month=Math.min(2,Math.floor(s.t/3)))=>requests.find(x=>x.id===has(s,'request'+month))
export const deliver = (s:State,r:Request)=>{
  const t=s.tales.filter(x=>Math.floor(x.turn/3)===r.month&&completed(x.result))
  return r.count(s,t)
}
export const completedDeal=(s:State,r:Request)=>has(s,'paid'+r.month)
export function agree(s:State,id:string){
  const r=requests.find(x=>x.id===id)
  requireThat(s.t%3<2,'Покупатели уже закрыли книги. Подпись до 20-го числа.')
  requireThat(r&&Math.floor(s.t/3)===r.month&&!currentRequest(s),'В месяц доступен один договор с покупателем.')
  meeting(s)
  s.replies.push({id:'request'+r.month,turn:s.t,option:id,line:r.title})
  book(s,'money','note','Подряд · '+r.title,'Засчитывают успешные возвращения всего месяца. Сверка после каждого рейса.','contracts')
}
export function collect(s:State){
  const r=currentRequest(s)
  if(!r||completedDeal(s,r))return
  const d=deliver(s,r)
  if(d<r.goal&&s.t%3!==2)return
  const win=d>=r.goal
  s.replies.push({id:'paid'+r.month,turn:s.t,option:win?'win':'loss',line:r.title})
  if(win){
    cash(s,r.price,'contract','Подряд · '+r.title)
    if(r.id==='bell')work(s,'forge',5)
    if(r.id==='moss')work(s,'lab',5)
    if(r.id==='survey')work(s,'office',6)
    if(r.id==='load')work(s,'market',6)
    if(r.id==='veteran')rep(s,'free',8)
    if(r.id==='white')rep(s,'guild',10)
    if(r.id==='village')rep(s,'locals',10)
    if(r.id==='teams')rep(s,'lord',8)
    if(r.id==='bed')rep(s,'locals',6)
    merit(s,5,'pacts')
  }else{
    cash(s,-r.penalty,'contract','Неустойка · '+r.title)
    rep(s,'guild',-3)
  }
  book(s,'money',win?'up':'down',r.title+' · '+d+' / '+r.goal,win?'Покупатель выплатил '+r.price+' мон. '+r.extra:
    'Договор сорван. Удержано '+r.penalty+' мон. Доверие гильдии −3.','contracts')
}
