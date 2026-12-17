import type { State, Plot } from './types'
import { levels } from './data'
import { book, did, freeCash, meeting, meetLeft, merit, rep, requireThat, spend, sum } from './core'

interface Survey {
  title:string
  price:number
  why:string
  materials:string
  practice:string
  effect:[string,string,string]
  home:string
}
export const plots:Record<Plot,Survey>={
  pier:{title:'Гильдейская пристань',price:86,
    why:'Купцы заберут с верхних ярусов ещё один обоз товара.',
    materials:'за каждый груз с I–III ярусов стоимостью от 200 монет, принятый после разметки.',
    practice:'+1 за каждый груз с I–III на весах.',
    effect:['Ближний спрос выше на 1 800 монет до конца сезона.',
      'За новый выход на I–III ещё 50 к стоимости груза до потерь.',
      'Надбавка к стоимости вырастает до 100.'],
    home:'Между льдинами покачивается первая зимняя барка. Над водой со стуком идёт ворот. Хозяева домов с обоих берегов несут к пристани товар.'},
  tower:{title:'Дозорная вышка',price:80,
    why:'По ударам колокола смену хода слышно раньше, чем об этом узнают у входа.',
    materials:'за удачный выход на IV после разметки. Поход на V или VI в случае успеха считается за два.',
    practice:'+1 за возвращение с IV и глубже, +2 за помощь гонца или оплаченный поиск.',
    effect:['Заранее виден сдвиг. Поиск +2. Первый гонец бесплатен, без встречи. При чистом успехе с IV и глубже подводы увезут на 100 больше.',
      'Бесплатный запасной ход для своих и договорных отрядов. Подводы увезут на 150 больше.',
      'Дозорные выставили перила. Вынос +1 на IV и глубже.'],
    home:'Когда в Устье ударили в первый раз, с другого берега ответили ложкой по котелку. Теперь даже в темноте слышно, сколько человек ждать к ужину.'},
  street:{title:'Три избы за баней',price:96,
    why:'В тёплые дома переедут «Речные». Трое сработавшихся вольных ищут двор на зиму.',
    materials:'за каждого искателя с личным вкладом, который остался в стане. Сентябрьские вклады тоже считаются.',
    practice:'+1 за каждые три занятые постели за декаду, до 4.',
    effect:['Шесть новых мест и вольный отряд «Речные».',
      'Искатели ещё одну декаду ждут перемен, прежде чем уехать.',
      'Всем в стане −1 к усталости при ночлеге.'],
    home:'Мать принесла на новую улицу четыре горшка с углями. У четвёртого хозяина пока нет. Зато место под следующую избу уже расчистили.'}
}
export const plotIds=Object.keys(plots) as Plot[]
export const advance=20
export const savings=8
export const maxParts=5
export const landGrade=(xp:number)=>xp<3?1:xp<7?2:3
export const landRank=(s:State,k:Plot)=>s.deed?.plot===k&&s.deed.opening>=0?landGrade(s.deed.xp):0
export const wagonValue=(s:State,route:number)=>route<4?0:[0,100,150,150][landRank(s,'tower')]
export const openAny=(s:State)=>!!s.deed&&s.deed.opening>=0
export const bellFree=(s:State)=>!!landRank(s,'tower')&&!did(s,'firstBell')
export function gathered(s:State,k:Plot){
  if(k==='street')return Math.min(maxParts,s.folks.filter(p=>p.stake&&['hired','camp','retired'].includes(p.status)).length)
  const first=s.deed?.ordered??s.t
  const days=s.tales.filter(x=>x.turn>=first)
  if(k==='pier')return Math.min(maxParts,days.filter(x=>x.gross>=200&&x.route<4).length)
  return Math.min(maxParts,sum(days.filter(x=>x.route>=4&&['safe','touch'].includes(x.result.kind)).map(x=>x.route>=5?2:1)))
}
export const costLeft=(s:State,k:Plot)=>plots[k].price-advance-gathered(s,k)*savings
export function reservationProblem(s:State){
  if(s.end||s.t>5)return 'Права уже распределены.'
  if(s.deed)return 'Есть только один отвод.'
  if(s.t<3)return 'Землемер приедет 1 октября.'
  if(meetLeft(s)<1)return 'Нужна одна личная встреча.'
  if(freeCash(s)<advance)return 'На разметку нужно '+advance+' мон.'
  return ''
}
export function reservePlot(s:State,k:Plot){
  requireThat(Object.hasOwn(plots,k),'Участок не найден.')
  const reason=reservationProblem(s)
  requireThat(!reason,reason)
  meeting(s)
  spend(s,advance,'grant','Разметка · '+plots[k].title)
  s.deed={plot:k,ordered:s.t,paid:-1,opening:-1,unlocked:0,cost:advance,xp:0,jobs:0}
  merit(s,3,'town')
  book(s,'town','story',plots[k].title+' · межевые колья','Отвод записан за двором. Остаток за работу надо внести до закрытия 10 ноября.','plot')
}
export function paymentProblem(s:State){
  const d=s.deed
  if(!d)return 'Сначала разметьте один участок.'
  if(d.paid>=0)return 'Артель уже получила деньги.'
  if(s.end||s.t>6)return 'Пришёл ледостав. Срок расчёта прошёл.'
  const n=costLeft(s,d.plot)-freeCash(s)
  if(n>0)return 'Для завершения не хватает '+n+' мон.'
  return ''
}
export function payPlot(s:State){
  const d=s.deed
  const error=paymentProblem(s)
  requireThat(d&&!error,error)
  const amount=costLeft(s,d.plot)
  spend(s,amount,'grant','Оплата артели · '+plots[d.plot].title)
  d.paid=s.t
  d.unlocked=gathered(s,d.plot)
  d.cost+=amount
  book(s,'town','up','Артель получила деньги','Уплачено вместе с разметкой '+d.cost+' мон. '+(s.t<6?'Новоселье 1 ноября.':'Сегодня открытие.'),'plot')
}
export function visitSurveyor(s:State){
  if(s.t===3)book(s,'town','story','Землемер у брода',
    'Свободен один отвод. За октябрь можно поставить межевые колья. Действующий двор поможет со стройкой.','plot')
  if(s.t===5&&!s.deed)book(s,'town','note','Последние колья','До конца октября ещё можно разметить участок.','plot')
  if(s.t===6&&s.deed&&s.deed.paid<0)book(s,'town','down','Закончить до ледостава','Сегодня артель ждёт последней платы. Без неё разметку снимут.','plot')
  if(s.t===7&&s.deed&&s.deed.paid<0){
    rep(s,'locals',-5)
    book(s,'town','down','Землемер забрал колья','Срок вышел. Задаток у артели. Жители −5 доверия.','plot')
  }
}
export function openPlot(s:State){
  const d=s.deed
  if(!d||d.paid<0||d.opening>=0||s.t<6)return
  d.opening=s.t
  merit(s,5,'town')
  rep(s,'locals',6)
  book(s,'town','story',plots[d.plot].title+' · открытие',plots[d.plot].effect[0]+' Содержание +3 за декаду.','plot')
  return d.plot
}
export function usePlot(s:State,stays:number){
  const d=s.deed
  if(!d||d.opening<0)return
  const trips=s.tales.filter(x=>x.turn===s.t)
  const fuel=d.plot==='street'?Math.min(4,Math.floor(stays/3)):
    d.plot==='pier'?trips.filter(x=>x.route<4&&x.gross>0).length:
    trips.filter(x=>x.route>=4&&x.result.kind!=='lost').length+2*(s.stamps['aids'+s.t]||0)
  const before=landGrade(d.xp)
  d.xp+=fuel;d.jobs+=fuel
  const level=landGrade(d.xp)
  if(before!==level){
    book(s,'town','up',plots[d.plot].title+' · ступень '+levels[level],plots[d.plot].effect[level-1],'plot')
    merit(s,2,'town')
  }
}
export function townOutcome(s:State){
  const d=s.deed
  if(!d)return 'Три участка до весны остались пустыми. Без межевых кольев одному человеку их не занять.'
  if(d.opening<0)return 'Срубить успели лишь несколько стволов. Земля под стройку на эту зиму уходит из ваших рук.'
  const owners=s.folks.filter(p=>p.stake&&['hired','camp','retired'].includes(p.status)).length
  return plots[d.plot].home+' '+(owners>=4?'Свои имена вносят в книгу '+owners+' вкладчиков. Теперь даже новый хозяин дороги должен считаться с ними.':
    'Для общей записи не хватило соседей. Землемер оставил временную грамоту у постоялого двора.')
}