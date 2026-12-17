import type { Scale } from '../sim/receipt'
import { receipt, weighing } from '../sim/receipt'
import { deposit, freeCash, mark, numberWord, plus } from '../sim/core'
import { canPlan } from '../sim/routes'
import { leakFactors } from '../sim/forecast'
import { payroll, upkeep, winterCost } from '../sim/town'
import { policies } from '../sim/data'
import { places } from '../sim/shops'
import { figures, s } from './state'
import { B, C, I, aside, chip, h, metric, modal, more, note, small, split, tally, tip } from './common'
type Total=ReturnType<typeof receipt>
const digit=(n:number)=>String(Math.round(n*10)/10).replace('.',',')
const sign=(n:number)=>(n>=.05?'+':'')+digit(n).replace('-','−')
export const percent=(n:number)=>n>0&&n<.005?'&lt;1%':n<1&&n>.995?'&gt;99%':Math.round(n*100)+'%'
const mood=(n:number)=>n>.995?'ok':n<.4?'risk':'amber'
const expense=(str:string,amount:number,cls='fact')=>split(str,'<b>'+tally(amount)+'</b>',cls)
const avg=(str:string,amount:number,cls='fact')=>split(str,'<b>'+sign(amount)+'</b>',cls)
export function closeCost(calc:Total){
  const regular=upkeep(s)+weighing(calc.policy)+figures.fees
  const settle=calc.amount*.06+figures.refund+calc.service-calc.commission-calc.refining-calc.hire-regular
  return {regular,settle,after:s.cash+settle}
}
export function riskLink(){
  const o=figures.dist
  const text=o.target===0?'Месячный рубеж уже пройден':
    o.ok===0?(s.t%3===2?'Не хватает до плана. Нужен груз на ':'До конца месяца нужен груз на ')+o.target:
    'Закрыть '+(s.t===8?'осенний':'месячный')+' план этой баркой'
  const extra=(o.target>0&&o.ok>0||s.t%3===2&&o.target>0)?chip(percent(o.ok),mood(o.ok)):''
  return B('open:receipts',I('cash',18)+'<span class="grow"><b>'+text+'</b><small>Проверить выручку и сменить расчёт</small></span>'+extra+I('chevron',16),
    'rowbtn bulletin'+(!o.ok&&s.t%3===2?' urgent':''))
}
export function charges(){
  const p=payroll(s)
  return expense('Жалованье и дорога',-p.base)+expense('Открытые заведения',-p.places)+
    (p.groups?expense('Содержание дополнительных отрядов',-p.groups):'')+
    (p.crew||p.saved?expense('Помощники при мастерах',-p.crew-p.saved):'')+
    (p.saved?expense('Покрыли вкладчики',p.saved):'')+
    (p.board?expense('Общий отвод',-p.board):'')+(p.turn?expense('Зимний подвоз',-p.turn):'')+
    (p.aid?expense('Общий амбар',p.aid):'')+(p.fee?expense('Доплата',-p.fee):'')+
    expense('Содержание за декаду',-p.total,'total')+
    note('С III ступени на помощников уходит 2 монеты, с IV — 3. За каждого вкладчика в этом деле на 1 меньше. Новая ставка действует с момента открытия или повышения. За перемены при расчёте платим со следующей декады.')+
    (p.expansion.some(x=>x.base)?p.expansion.filter(x=>x.base).map(x=>expense(places[x.id].n+(x.relief?' · местные внесли '+x.relief:''),-x.cost)).join(''):'')+
    note('Зимний подвоз в ноябре зависит от владетеля. При нынешнем доверии '+s.trust.lord+' он обошёлся бы в '+winterCost(s)+' мон. за декаду. От 55 достаточно двух, от 35 нужно пять, ниже девять.')
}
const column=(n:number,max:number)=>Math.max(1.7,n/max*100).toFixed(2)
function bars(o:Total){
  const max=Math.max(...o.curve.map(q=>q.probability))
  const labels=o.curve.map(b=>b.volume+' · взнос '+b.volume/25+' · '+percent(b.probability))
  return `<div class="distribution" role="group" aria-label="Распределение сумм взноса">
      ${o.curve.map((b,i)=>`<span tabindex="0" role="img" aria-label="${labels[i]}" class="${b.volume>=o.target?'enough':''}"${tip(labels[i])}>
        <i style="height:${column(b.probability,max)}%"></i></span>`).join('')}
    </div>
    ${split('От '+o.low/25+' мон.','До '+o.high/25+' мон.','sums')}
    ${note('Возможный взнос с этой барки. Высота столбца показывает частоту, зелёным отмечена сумма, достаточная для месячного плана.')}
    ${more('Все суммы · '+o.curve.length,o.curve.map(b=>split('Груза на '+b.volume+' · взнос '+b.volume/25,'<b>'+percent(b.probability)+'</b>','fact')).join(''))}`
}
function policy(k:Scale){
  const chosen=s.policy===k
  const o=chosen?figures.dist:receipt(s,figures.due,k)
  const reserve=deposit({...s,policy:k})
  const miss=reserve+figures.fees-s.cash
  const station=moneyPolicy(k)
  const text=`<div>${split('<b>'+(chosen?I('check',16)+' ':'')+policies[k].name+'</b>',chip(percent(o.ok),mood(o.ok)))}
        <small>Средний недобор ${digit(o.missed)} · касса ${sign(closeCost(o).settle)}</small>
        <small>${station}</small></div>`
  return C('weight.'+k,text,'select-card'+(chosen?' on':''),chosen?'В силе':'Установить способ расчёта',
    miss>0?'Не хватает '+miss+' мон. с учётом припасов.':'')
}
export const moneyPolicy=(k:Scale)=>k==='now'&&s.street.market.path==='two'?policies[k].info.replace('12','6'):policies[k].info
export function scaleSheet(){
  const o=figures.dist
  const q=mark(s),left=Math.max(0,q-s.collected),dates=2-s.t%3
  const {settle,after}=closeCost(o)
  const enough=left===0?'План месяца уже выполнен.':('Нужно внести ещё '+left+' мон. Для этого принимаем груза на '+o.target+'.')
  const later=dates?'После печати ещё '+numberWord(dates,'декада','декады','декад')+' до сверки.':'Последняя барка месяца.'
  const ok=figures.free>=0
  return modal('К этой барке · '+numberWord(figures.due.length,'возвращение','возвращения','возвращений'),'Насколько близок план',
    `${aside('<b>'+enough+'</b> '+later+(ok?'':' Для выхода не хватает денег на припасы.'),ok?'teal':'warn','flag')}
    <div class="metrics tight">${metric('По плану',s.collected+' / '+q)}
      ${metric('Достичь сейчас',percent(o.ok),'Вероятность достичь именно взноса. Условия по долгу и отрядам в неё не входят.')}
      ${metric('Внесём в среднем',digit(o.amount/25))}${metric('Касса после рейсов','≈ '+digit(after))}</div>
    ${canPlan(s).length?B('open:destinations',I('map',16)+' Сравнить маршруты','btn soft sm full'):''}
    ${bars(o)}
    ${h('Сравнить оплату',chip('Свободно · '+freeCash(s)))}
    ${note('Нажмите, чтобы сразу изменить расчёт. Процент показывает шанс закрыть месячный план этой баркой. В кассе учтены рейсы и содержание.')}
    <div class="stack">${(['normal','now','audit'] as Scale[]).map(policy).join('')}</div>
    ${h('Что изменит кассу',chip('Среднее'))}
    ${avg('Доля двора с добычи',o.amount*.06)}
    ${o.service?avg('Аренда, караван и торг',o.service):''}
    ${o.commission?avg('Плата меняле',-o.commission):''}
    ${o.refining?avg('Доводка на месте',-o.refining):''}
    ${o.hire?avg('Поиски отставших',-o.hire):''}
    ${figures.refund?expense('Возврат премий при отказе',figures.refund):''}
    ${expense('Припасы',-figures.fees)}
    ${weighing(o.policy)?expense('Вторые весы',-weighing(o.policy)):''}
    ${expense('Содержание',-upkeep(s))}
    ${avg('В среднем за рейсы и содержание',settle,'total')}
    ${more('Сколько стоит содержать стан',charges())}
    ${note('Касса сейчас '+s.cash+' мон. Постой, месячные премии и заказы, взыскания, письма и долги считаются отдельно. Новый аванс покроет нехватку при итоговом расчёте в пределах поручительства.')}
    ${figures.due.length?h('Риск недостачи')+figures.due.map(r=>more(r.g.name+' · '+r.leak+'%',
      leakFactors(s,r.view.job).map(x=>split(x.why,plus(x.amount),'fact')).join('')+
      note('Риск от 0 до 50%. Из партии дороже 50 монет может пропасть часть на 50. Специализация «Склад» возмещает первую такую недостачу.'))).join(''):''}
    ${more('Откуда взят прогноз',note('Для каждого возвращения на этой декаде взяты все десять вариантов дороги. На весах есть отдельная вероятность недостачи. Складываем все сочетания с учётом их частоты, одной возможной доводки и доступной страховки. Смена плана обновит расчёт.'))}`,
    small('go:money','К счетам')+B('close','Закрыть','btn primary'),'medium')
}
