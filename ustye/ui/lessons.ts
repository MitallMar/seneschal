import type { Order, Team } from '../sim/types'
import { activeFolk, freeCash, gear, has, lit, mark, meetLeft, person, plus, team } from '../sim/core'
import { act, play } from '../sim/game'
import { ledger } from '../sim/travel'
import { demandAt, preview } from '../sim/forecast'
import { currentRequest, deliver, requests } from '../sim/contracts'
import { atlas, weather } from '../sim/maze'
import { hireCost } from '../sim/people'
import { buildPrice, fits, supply, upkeep } from '../sim/town'
import { homeForecast } from '../sim/strain'
import { alternative, targetFor } from '../sim/school'
import { s, base, run, figures, ui } from './state'
import { aside, note, split, sub } from './common'
import { cashPlan, cargoPlan, reserve, spendNote } from './insight'

export const lessons=[
  ['Деньги до первой барки','90 дней — 9 декад. Печать закрывает 10 дней. Отложите плату за содержание и припасы, проверьте залог у весов. На расходы сейчас идут только деньги в сундуке. Чтобы найти недостачу, вычтите свободную сумму из цены. Верните покупку через Z до печати, пересмотрите приказ или откройте «Счета» и возьмите аванс. Каждая ссуда стоит ещё монету. Автопокрытие снижает доверие на 6, три подряд лишают грамоты.'],
  ['Что у нас уже есть','Сначала посмотрите, кто здоров. Наём у ворот оставляет человека в резерве. Переведите его в свой отряд или соберите новый из 2–8 человек. За встречу можно принять двоих. В «Снабжении» сравните оставшиеся выходы и качество. Бесплатная выдача бережёт деньги. Для каждого выхода нужны свободные места под вещи, всего их три.'],
  ['Сколько нужно добыть','Из 100 на весах 70 получают искатели, 20 владетель, 6 двор и 4 гильдия. Умножьте недостающий взнос на 25. Разделите на число оставшихся барок и сравните со средним по всем отрядам. Доводка может прибавить груз, утайка отнимает 50. Счёт накопительный. Пропущенный срок сентября или октября можно наверстать ценой доверия и премии.'],
  ['Первый промысел','Путь — ориентирование, Защита — безопасность людей, Вынос — подъём груза. Путь 6 / 4 даёт запас +2 до встречи. Помеха −3 оставит −1. Решает худшая разница по трём строкам. При −1 цель обычно выполнена с потерей части груза. В «Расчёте исходов» проверьте варианты. Выбор на карте — черновик до нажатия «Назначить выход».'],
  ['Два отряда — два участка','Своих можно перестраивать. Вольные идут сами, разовый уговор стоит премии. Сезонный договор даёт право назначать цель и выдавать вещи, состав и предел риска остаются за старшим. Вольные тоже сдают груз. На общей жиле уменьшаются доли обоих. Сравните итог всех отрядов и срок возвращения.'],
  ['Первый подряд','Один покупатель на месяц. До второй печати оставьте одну встречу на подпись. Засчитываются подходящие успешные выходы с начала месяца, включая вольных. Когда выполните условие, деньги поступят в кассу при расчёте. При срыве в конце месяца спишут штраф и 3 доверия гильдии. Взнос считают отдельно.'],
  ['Цена большого груза','Промысел обычно даёт +1 усталости, ниже III ещё +1, «До отказа» ещё +1. Смотрите прогноз по каждому. Средняя усталость ослабляет три показателя, при 6 у одного здорового участника весь отряд не выйдет. Отдых занимает декаду и снимает до 6. Помогают лекарь, баня и замена. С IV уровня и «Уговором» I вечер снимает до 2 (с III ступени до 3) у здоровых, поднимает настроение до +8 и сыгранность. Уходит личный день месяца. Выход остаётся возможным.'],
  ['Самостоятельная декада','Сначала сроки и обязательства. Затем люди, рабочие участки, оснастка и цена темпа. Перед печатью сверьте выручку с расходами. В сводке откройте рассказ и движение денег. Повтор зачёта доступен сразу после третьей барки учебной осени, до новых распоряжений.']
]
export interface Step {
  id:string
  chapter:number
  title:string
  detail:string
  where?:string
  target?:string
  read?:boolean
  quiz?:{options:string[],correct:number,why:string}
}
const marked=(id:string)=>!!run.school?.marks.includes(id)
const step=(chapter:number,id:string,title:string,detail:string,where?:string,target?:string,read=false):Step=>
  ({chapter,id,title,detail,where,target,read})
const ask=(chapter:number,id:string,title:string,detail:string,options:string[],correct:number,why:string):Step=>
  ({...step(chapter,id,title,detail),quiz:{options,correct,why}})
const round=Math.round
const body=(a:string)=>note(a)
const seal=(chapter:number)=>{
  const risk=figures.free<0
  const req=currentRequest(s)
  return step(chapter,'seal','Сверьте приказы перед печатью',cargoPlan()+cashPlan()+
    body('Печать завершит десять дней. Вернуть приказ клавишей Z можно только до неё. Проверьте имена и места в сводке.'+
      (req?' Уже подписан подряд «'+req.title+'». Покупатель проверит груз при расчёте.':s.t===0?' Подряд подпишем во второй декаде, когда обновятся встречи.':' Сегодня последняя возможность подписать подряд.')),
    risk?'money':'review',risk?'open:receipts':'seal')
}
function issue(id:number){
  const g=team(s,0),x=s.kit.find(a=>a.id===id)
  const rope=id===1
  if(!x||x.owner===0)return
  if(x.owner!==null)return recover(rope?2:4,'Запас уже выдан другому отряду. В «Снабжении» его можно вернуть в кладовую.')
  const reason=fits(s,g,x.good,x.id)
  if(reason)return recover(rope?2:4,reason)
  const price=supply(s,x.good).price
  return step(rope?2:4,'issue'+id,rope?'Выдайте «Стрижам» крючья и трос':'Выдайте сигнальный шнур из запаса',
    body(rope?'Не торопитесь платить кузнецу. Трос I уже лежит на полке, осталось выходов · '+x.left+'. Вынос +1 и страховка при тяжёлом срыве выноса. Новый стоит '+price+'.':
      'Сигнальный шнур II даст Путь +2, его хватит ещё на '+x.left+' выхода. За привозной I пришлось бы отдать '+price+' за Путь +1. Выдача не тратит встречу.')+
    body('На карточке заказа найдите зелёную кнопку бесплатной выдачи. Иметь вещь в кладовой мало, её нужно отдать отряду.'),
    'stock','do:equip.'+id+'.0')
}
function recover(chapter:number,why:string){
  if(!run.draft.length)return step(chapter,'detour','Условия изменились',aside(why,'warn')+
    body('Эта декада уже началась в других условиях. Выберите доступный промысел самостоятельно. После печати сверим ваш результат.'),'review','seal')
  return step(chapter,'recover','Условия изменились',aside(why,'warn')+
    body('Снимите лишнее распоряжение через Z или откройте список встреч и верните начало декады. Можно продолжить по своему плану — после печати разберём ваш результат.'),'meetings','undo')
}
function mapTask(chapter:number,route:number,order:Order,detail:string){
  const g=team(s,0)
  const choice={...g,route,order,via:-1,backup:false}
  const v=preview(s,choice)
  if(v.stop)return recover(chapter,v.stop)
  const title=order==='press'?'Назначьте выход «До отказа»':'Назначьте «Стрижам» маршрут «'+atlas[route].name+'»'
  const draft=ui.selected===0&&ui.route===route&&ui.mode===order
  const key=ui.selected!==0||ui.route!==route?'route:'+route:!draft?'order:'+order:'assign'
  return step(chapter,'map'+route+order,title,detail+
    body('Карта меняет черновик. '+(key==='assign'?'Цель и темп выбраны. Закрепите их кнопкой «Назначить выход».':'Выберите '+(key.startsWith('order')?'темп «'+(order==='press'?'До отказа':'Промысел')+'»':'участок «'+atlas[route].name+'»')+'.')),'map',key)
}
function first(g:Team):Step{
  const price=buildPrice(s,'clinic')
  if(!marked('accounts'))return step(1,'accounts','Откройте расчёт ближайшей барки',
    body('«Сначала отложи жалованье. Пока товар внизу, им ещё никому не заплатишь».')+
    body('У вас 90 дней — девять декад по десять. В конце каждого месяца сверят взнос. Первую барку подготовим вместе. Постройку города и дальние переходы пока отложим.')+
    cashPlan()+body('В «Счетах» откройте выделенную строку приёмки. Она показывает диапазон поступлений, если сегодня оставить всё как есть.'),
    'money','open:receipts',true)
  if(!marked('reserve'))return ask(1,'reserve','Сколько можно потратить без выручки?',cashPlan()+
    body('Учитывайте резерв у весов, припасы и обязательное содержание. Даже если отряды останутся в стане, жалованье платить придётся.'),
    [s.cash+' мон.',reserve()+' мон.',s.cash+round(figures.likely*.06)+' мон.'],1,'Из кассы вычтите всё занятое и обязательное. Ожидаемые 6% ещё не в сундуке.')
  if(!marked('advance')&&s.debt+6<=30)return step(1,'advance','Проверьте цену аванса без займа',
    body('На счёте пока хватает монет. Представьте, что свободны лишь 2, а на припасы нужно 5. Как закрыть разрыв до отплытия?')+
    body('Откройте в «Счетах» пробный расчёт кнопкой «Проба аванса 5». Это пример без подписи. Сравните кассу и долг, затем закройте расчёт.'),'money','sampleLoan',true)
  if(!marked('gap'))return ask(1,'gap','Как оплатить выход при нехватке?',
    body('Пример на полях. Свободно 2 монеты, припасы стоят 5. Отряд должен выйти сегодня. Снять покупку уже нельзя, поручительство свободно.'),
    ['Дождаться 6% с этого рейса','Заплатить из взноса','Взять 5, вернуть 6'],2,
    'Для отправки нужны ещё 3 сейчас. Самый малый аванс в «Счетах» даёт 5. Долг вырастет на 6. Автопокрытие в конце декады не оплатит отправку заранее.')
  if(!lit(s,'clinic')&&!has(s,'milen')){
    if(!meetLeft(s)||freeCash(s)<price)return recover(1,'На лечебницу нужно '+price+' монет и одна встреча.')
    return step(1,'clinic','Откройте лечебницу для Милена',body('Автоматическое покрытие недостачи стоит доверия. Три подряд — отзыв грамоты. Сегодня заём не нужен.')+
      body('Открытие стоит '+price+' и одну встречу. Содержание вырастет с '+upkeep(s)+' до '+(upkeep(s)+1)+' за декаду. Без выручки останется '+(reserve(price)-1)+' сверх этих расходов. Так Милен вернётся уже ко второй барке. Понадобится ещё ответить на письмо.'),'site.clinic','do:build.clinic')
  }
  if(!has(s,'milen'))return step(2,'milen','Примите Милена в лечебнице',
    body('Открытие само по себе не лечит. В письме выберите «Принять в своей лечебнице». Денег и встреч не требуется. Сегодня он отдыхает. На лодку ушли бы 13 монет и встреча.'),'letter.milen','do:reply.milen.ward')
  if(!marked('crew'))return step(2,'crew','Проверьте состав «Стрижей»',
    body('Сегодня в строю · '+activeFolk(s,g).map(p=>s.names[p.id]).join(', ')+'. Раненые не добавляют силы. Откройте карточку Радко, старшего отряда. Сверьте его навыки и состояние. На промысел нужно хотя бы двое здоровых.'),'teams','open:hero.0',true)
  const hire=person(s,12),fee=hireCost(s,12)
  if(hire.status==='loose'){
    const req=currentRequest(s)
    let trial
    try{trial=act(s,'hire.12')}catch(error){
      return recover(2,(error instanceof Error?error.message:'Наём пока закрыт.')+
        (req?' Подряд «'+req.title+'» уже подписан. Можно отменить подпись и отложить её до следующей декады. Или оставьте договор и продолжайте со своим составом.':''))
    }
    const second=meetLeft(s)===meetLeft(trial)
    return step(2,'hire','Наймите Ормака в резерв',body('Нужен ещё один защитник. У ворот подпишите Ормака за '+fee+'. Встреч осталось '+meetLeft(s)+'. '+(second?'Ещё одна подпись входит в уже начатую встречу.':'Один приём покрывает двух новичков. Второго пока не берём.')+(req?' Подряд «'+req.title+'» уже подписан.':' Встречи вернутся через десять дней, тогда подпишем подряд.'))+spendNote(fee),'gate','do:hire.12')
  }
  if(hire.status==='camp')return step(2,'move','Переведите Ормака в «Стрижи»',body('В резерве он ждёт во дворе. Галочка слева отмечает человека в новую связку из 2–8 человек. Для усиления действующей нажмите «В „Стрижи“». Перевод бесплатный и без встречи.'),'gate','do:move.12.0')
  const rope=issue(1)
  if(rope)return rope
  if(!marked('share'))return ask(3,'share','Сколько из ста останется двору?',
    body('Сначала весы. Из каждых 100 принятого товара люди получают 70, владетель 20, головной двор 4 в зачёт плана. Остальное — наши расходы и рост.'),['6 монет','10 монет','4 монеты'],0,'100 − 70 − 20 − 4 = 6. Взнос гильдии нельзя потратить из кассы.')
  if(!marked('tonnage'))return ask(3,'tonnage','Сколько товара нужно за сентябрь?',
    body('К 30 сентября требуется '+mark(s)+' взноса. Каждая сотня груза даёт 4 в план и 6 в кассу. Содержание сейчас '+upkeep(s)+' за декаду. Сколько надо принять за три барки?'),
    ['440','650','1 100'],2,'Каждую монету взноса приносит товар на 25. Нужно 44 × 25 = 1 100. Успешный выход сам по себе план не закрывает.')
  if(!marked('pace'))return step(3,'pace','Сверьте темп в счетах',
    cargoPlan()+body('Для 1 100 за три барки нужно в среднем 367 за декаду. Это около 22 в кассу до расходов. Сейчас содержание '+upkeep(s)+'. Сравните обе команды и откройте строку приёмки. Затем попробуем более богатый участок.'),'money','open:receipts',true)
  if(!marked('path'))return ask(4,'path','Какой запас оставит встреча?',
    body('Путь — ориентирование, Защита — безопасность людей, Вынос — подъём груза. Слева готовность команды, справа требование участка с погодой.')+
    aside('<b>Путь 6 / 4</b> · запас +2. Встреча уменьшит Путь на 3. Сколько останется сверх требования?','teal'),
    ['+2','−1','+3'],1,'6 − 4 − 3 = −1. Самая слабая из трёх разниц решает исход. При −1 можно выполнить цель, но оставить часть товара.')
  const test={...g,route:3,order:'work' as const}
  const v=preview(s,test),j=v.job,need=demandAt(j,s.routes[3].weather)
  const sheet=body('Упавший колокол · '+weather[s.routes[3].weather].name+'. До встречи по строкам «Путь / Защита / Вынос»')+
    split('<b>'+j.forecast.join(' / ')+'</b>','требуется '+need.join(' / '),'fact')+
    body('Запасы · '+j.forecast.map((x,i)=>plus(x-need[i])).join(' / ')+'. '+(v.stop||'Успех '+v.clear+'%.')+' Подъём уже подстрахован тросом.')
  if(!marked('odds'))return step(4,'odds','Разберите условия у Колокола',sheet+body('Откройте «Расчёт исходов». Проверьте, где мало запаса и как его меняют встречи. Пока только смотрим.'),'bell','open:odds.try',true)
  const cord=issue(3)
  if(cord)return cord
  if(g.route!==3||g.order!=='work')return mapTask(4,3,'work',sheet+body('Со шнуром запас Пути вырос на 2. Сравните процент успеха и диапазон добычи. Даже при 100% встреча может забрать часть товара. Вольные выберут свою цель.'))
  return seal(4)
}
// Closed command lists never mutate. Rebuild the public estimate as it
// stood just before that seal, even after a reload or a different attempt.
const quotes=new WeakMap<string[],ReturnType<typeof ledger>>()
function sealedForecast(t:number){
  const draft=run.turns[t]
  let quote=quotes.get(draft)
  if(!quote){
    quote=ledger(play({...run,turns:run.turns.slice(0,t),draft}))
    quotes.set(draft,quote)
  }
  return quote
}
export function manifest(t:number){
  const r=s.reports[t]
  if(!r)return ''
  const list=s.trades.filter(x=>x.turn===t)
  const before=r.cash-r.delta,f=sealedForecast(t)
  const x=s.tales.find(x=>x.turn===t&&x.team===0)
  return sub('Барка '+(t+1)+' · принято '+r.posted,'в план +'+(r.posted/25))+
    body('Ждали в среднем '+round(f.likely)+' товара ('+f.low+'–'+f.high+'), с него ≈ '+round(f.likely*.06)+' мон. На весах '+r.posted+', в кассу с добычи '+round(r.posted*.06)+'.')+
    split('Утром',String(before),'fact')+
    list.map(a=>split(a.label+(a.gross?' · груз '+a.gross:''),'<b>'+plus(a.amount)+'</b>','fact')).join('')+
    split('<b>В кассе '+r.cash+'</b>','за декаду '+plus(r.delta),'total')+
    (x?body('«Стрижи» · '+x.result.danger.name+'. Поправка встречи · '+x.result.danger.mod.map(plus).join(' / ')+'. Итоговый запас Пути, Защиты и Выноса · '+x.result.diff.map(plus).join(' / ')+'. '+x.turnBack):body('У «Стрижей» на этой барке нет возврата.'))+
    s.tales.filter(a=>a.turn===t&&a.missed).map(a=>body(team(s,a.team).name+' · до весов недосчитались '+a.missed+'. Причину можно выяснить по письму.')).join('')
}
function second(g:Team):Step{
  const i=s.tales.findIndex(x=>x.turn===0&&x.team===0)
  if(!marked('story')&&i>=0)return step(4,'story','Прочтите рассказ «Стрижей»',
    manifest(0)+body('Раскройте строку отряда в сводке. Сравните ожидаемое с тем, что дошло до весов. Встреча могла изменить слабое место.'),'report.0','open:tale.'+i,true)
  const r=s.reports[0]
  if(!marked('actual')&&r.posted>0)return ask(4,'actual','Сколько принесла сама добыча?',manifest(0)+
    body('Отделите долю 6% со всех грузов от постоя, содержания и покупок.'),
    [String(r.posted/25),String(r.posted*.06),String(r.posted)],1,
    'Только строки с грузом. '+r.posted+' × 6% = '+round(r.posted*.06)+'. Изменение кассы за декаду учитывает и остальные операции.')
  const test={...g,route:2,order:'work' as const},other=alternative(s,test)
  const collision=alternative(s,{...test,route:3})
  const rivals=preview(s,{...test,route:3})
  const compare=body('Свой отряд повторяет приказ, пока хватает сил. Вольные идут сами. На договоре можно выбрать участок и снабдить отряд, но старший сохраняет состав и право отказаться.')+
    (rivals.rivals.length?body('У Колокола уже '+rivals.rivals.join(', ')+'. Доля «Стрижей» до встречи '+rivals.job.claim+' вместо '+rivals.job.quote.alone+' в одиночку.'):body('На этот раз «Стрижи» не встречают соседей у Колокола.'))+
    split('Все у весов · наши у Колокола','≈ '+round(collision.likely),'fact')+
    split('Наши в Мшистом саду','≈ '+round(other.likely),'fact')
  if(!marked('neighbour')&&!team(s,1).gone)return step(5,'neighbour','Посмотрите, куда идут «Крачки»',
    compare+body('Выберите «Крачек» над картой. Посмотрите цель. Платить за уговор или нанимать их не нужно.'+(currentRequest(s)?' Подряд уже подписан.':' Оставьте одну встречу для покупателя.')),'map','pick:1',true)
  if(!marked('split')&&collision.likely!==other.likely)return ask(5,'split','Какой приказ даст больше товара в среднем?',compare+
    body('Сравниваем «Промысел» у обоих участков. Прогноз включает всех, кто поспеет к этой барке.'),
    ['Колокол','Мшистый сад'],Number(other.likely>collision.likely),'Выберите большее среднее по всем отрядам. Два удачных выхода на одной жиле делят её стоимость.')
  if(g.route!==2||['train','rest'].includes(g.order))return mapTask(5,2,'work',compare+
    body('Вернитесь к своим. Оставьте обычный промысел и выберите Мшистый сад. За смену цели своего отряда платить не надо.'))
  const req=currentRequest(s)
  const moss=requests.find(x=>x.id==='moss')!,count=deliver(s,moss)
  if(!req){
    if(!meetLeft(s))return recover(6,'Сегодня последний день подписи. Верните одну встречу, отменив прежний приказ.')
    return step(6,'contract','Подпишите выполнимый подряд',
      body('До второй печати осталась одна возможность договориться с покупателем. Подпись стоит 1 встречу из '+meetLeft(s)+', монет не требует. Зачтут весь месяц.')+
      body('«Сухой мох» · успешных возвращений с грузом из сада уже '+count+' из 2. '+(count?'Засчитали и чужой выход.':'Нужны два возвращения до конца сентября.')+
        ' За выполнение +16 в кассу, за срыв −5 и −3 доверия гильдии. Этот платёж не заменит 4% в план.')+
      body('Сравните с металлом и постоем. Эрла советует «Сухой мох» под наш маршрут.'),'contracts','do:agree.moss')
  }
  if(!marked('deal'))return ask(6,'deal','Куда поступит оплата покупателя?',
    body('Подписан подряд «'+req.title+'». '+req.check+' · '+deliver(s,req)+' / '+req.goal+'. Награда '+req.price+', штраф '+req.penalty+'. Проверка после каждого рейса. Встреч осталось '+meetLeft(s)+'.'),
    ['Взнос гильдии','Людям в кошельки','В кассу двора'],2,'Покупатель платит двору. В плане меняется только доля принятого груза.')
  if(!s.master.word&&s.master.points)return step(7,'word','Освойте «Уговор» I',
    body('Потратьте одно очко уровня. Монеты и встречи останутся. Наём станет дешевле. С IV уровня старшины эта школа позволит провести «Вечер за одним столом». Личный день и обычные встречи считаются отдельно.'),'master','do:study.word')
  if(!has(s,'stall')&&meetLeft(s)>0&&freeCash(s)>=9)return step(7,'helper','Возьмите помощника у весов',
    body('Скупщик предлагает живые деньги — 12 сейчас и по 2 с партии. Взамен риск утайки вырастет на 14 пунктов. Для большого груза выберем помощника. За 9 монет и одну встречу риск снизится на 5 пунктов до зимы, торг получит 6 опыта. Это не страховка от всех потерь.')+spendNote(9),'letter.stall','do:reply.stall.joint')
  if(!gear(s,g).some(x=>x.good==='case')){
    const stock=s.kit.find(x=>x.good==='case'&&x.owner===null)
    const price=supply(s,'case')
    const reason=fits(s,g,'case')||(!stock&&(price.reason||freeCash(s)<price.price&&'Не хватает на чехлы.'))
    if(reason)return recover(7,reason)
    return step(7,'case',stock?'Выдайте чехлы из кладовой':'Закажите вощёные чехлы для «Стрижей»',
      body('Сад · '+weather[s.routes[2].weather].name+'. Чехлы добавляют Вынос. В сырости дают ещё 50 товара до поправки на срыв. Это до 3 монет двору и 2 в план с рейса. '+(stock?'Свой запас выдаём бесплатно.':'Своих нет. Цена '+price.price+', хватит на '+price.max+' выхода. Встречу не тратим. Это покупка ради груза, за два выхода одна прибавка в кассу цену не окупит.'))+
      (stock?'':spendNote(price.price)),'stock',stock?'do:equip.'+stock.id+'.0':'do:buy.case.0')
  }
  const pace=(order:Order)=>{
    const choice={...g,order},v=preview(s,choice)
    const load=homeForecast(s,v,atlas[g.route].tier)
    return split(order==='work'?'Промысел':'До отказа','≈ '+round(alternative(s,choice).likely)+' · '+(v.stop||v.clear+'%'),'fact')+
      body('Усталость к утру · '+load.map(x=>s.names[x.p.id]+' '+x.p.fatigue+'→'+x.fatigue).join(', ')+'.')
  }
  const strain=body('Сравним общий груз у весов и успех «Стрижей». «До отказа» даёт около +35% к базовой добыче, Защита −1, Вынос −2 и ещё +1 усталости. Срыв опаснее.')+pace('work')+pace('press')
  if(!marked('fatigue'))return ask(7,'fatigue','При каком числе отряд не выйдет?',strain+
    body('Общая усталость ослабляет отряд раньше. Для запрета хватает 6 у одного здорового. Отдых на декаду снимает до 6, лекарь может помочь сразу.'),
    ['6 хотя бы у одного','6 в среднем','Только 8 у старшего'],0,'Порог проверяют по каждому. Даже один уставший задержит остальных. Дайте отдохнуть или перестройте состав.')
  if(g.order!=='press')return mapTask(7,2,'press',strain+body('Сравните темпы на карте и закрепите большой груз. Отдельной оплаты за темп нет.'))
  return seal(7)
}
export function lesson():Step|undefined{
  if(!run.school||run.school.off||ui.page!=='game'||s.t>3||s.end&&s.t!==3)return
  const g=team(s,0)
  if(s.t===3)return step(8,'result','Разберите итог сентября','')
  if(s.t===2){
    if(!marked('exam'))return step(7,'debrief','Сверьте усталость и оплату',manifest(1)+
      sub('Усталость · до / после пути / утром')+
      (base.tales.find(x=>x.turn===1&&x.team===0)?.strain.map(x=>split(s.names[x.id],x.start+' → '+x.fatigue+' → '+person(base,x.id).fatigue,'fact')).join('')||body('Своего выхода в эту декаду не было.'))+
      body('Сравните состояние у весов и после восстановления дома. Баня помогает между рейсами. На отметке 6 придётся менять людей, лечить или дать передышку.')+
      body('Вечер за одним столом доступен с IV уровня и «Уговором» I. Это один личный день месяца, без монет и встреч. Здоровые снимут до 2 усталости, прибавят до 8 настроения и лучше сработаются. Выход в ту же декаду возможен. Отдых вместо выхода занимает все десять дней.'))
    return step(8,'exam','Последняя барка сентября',body('Ваши решения, ваши последствия. Проверьте прежние приказы. Я подожду у весов.')+
      aside('Примите товара хотя бы на <b>'+targetFor(base)+'</b>. Оставьте запас на одно следующее содержание без долга. Верните «Стрижей» во двор с двумя или более здоровыми, без опасной тяги и с усталостью каждого не выше 4.','teal')+
      body('Для месячного плана ещё нужно товара на '+figures.dist.target+'. Зачёт может требовать больше. Сейчас содержание '+upkeep(s)+'. После печати сможете вернуться к утру 21 сентября.'))
  }
  if(g.gone||g.active||g.missing)return step(s.t?6:4,'detour','У «Стрижей» другой путь',body('Своих сейчас нет во дворе. Продолжайте с доступными отрядами. До печати можно вернуть прежние решения.'),'review','seal')
  const next=s.t===0?first(g):second(g)
  if(next.target?.startsWith('do:')&&next.id!=='hire'){
    try{act(s,next.target.slice(3))}
    catch(error){return recover(next.chapter,error instanceof Error?error.message:'Распоряжение сейчас недоступно.')}
  }
  return next
}
