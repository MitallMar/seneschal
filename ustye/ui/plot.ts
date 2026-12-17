import type { Plot } from '../sim/types'
import { levels } from '../sim/data'
import { freeCash, shortDate } from '../sim/core'
import { residents } from '../sim/settlers'
import { advance, costLeft, gathered, landGrade, maxParts, openAny, paymentProblem, plotIds, plots,
  reservationProblem, savings, townOutcome } from '../sim/plots'
import { s } from './state'
import { B, C, I, aside, bar, chip, cost, face, label, metric, modal, note, small, split, sub } from './common'

const map:Record<Plot,{x:number;y:number;size:number;pin:string;icon:string;area:string}>={
  pier:{x:14,y:42,size:.188,pin:'Пристань',icon:'wave',area:'polygon(7% 33%,16% 31%,21.6% 35%,22% 43.8%,18% 49.5%,11% 49%,7.3% 47%)'},
  tower:{x:66.4,y:50.5,size:.223,pin:'Дозор',icon:'flag',area:'polygon(60.7% 47%,67.5% 37.9%,71.8% 43.5%,71.2% 55.8%,66.7% 62.4%,60.9% 62%)'},
  street:{x:35.1,y:79.4,size:.208,pin:'Избы',icon:'home',area:'polygon(27% 74%,33% 70%,40.1% 73%,43.5% 79%,42.5% 86%,32% 87.6%,27.2% 84.9%)'}
}
export function builtPlot(view=s){
  const d=view.deed
  return d&&d.opening>=0?`<div class="art scene" style="background-image:var(--a-rights);clip-path:${map[d.plot].area}"></div>`:''
}
export function sitePin(){
  const d=s.deed
  if(!d&&(s.t<3||s.t>5||s.end)||d&&d.paid<0&&s.t>6)return ''
  const pos=map[d?.plot||'tower']
  const built=openAny(s)
  const title=d?plots[d.plot].title:'Первый отвод земли'
  return B('open:plot',I(built?pos.icon:'scroll',17)+' <b>'+(d?pos.pin:'Отвод')+'</b>'+
    (d&&built?'<span>'+levels[landGrade(d.xp)]+'</span>':''),
    'pin land-pin'+(built?'':' land-plan'),title,`style="left:${d?pos.x:64}%;top:${d?pos.y:56}%" aria-label="${title}"`)
}
function detail(k:Plot){
  const u=map[k],w=u.size,h=w*16/15
  const x=(u.x-w*50)/(1-w),y=(u.y-h*50)/(1-h)
  return `<div class="plot-art" role="img" aria-label="${plots[k].title}" style="background-size:${100/w}% auto;background-position:${x}% ${y}%"></div>`
}
function stages(k:Plot,n=0){
  return `<div class="ladder">${plots[k].effect.map((text,i)=>`<div class="${i<n?'learnt':i===n?'learning':''}">
    <b>${levels[i+1]}</b><span>${text}</span></div>`).join('')}</div>`
}
function selectPlot(k:Plot){
  const v=plots[k]
  const error=reservationProblem(s)
  return `<article class="plot-card">
    ${detail(k)}
    <div>${split('<h3>'+v.title+'</h3>',chip((v.price-maxParts*savings)+'–'+v.price+' мон.'))}
    ${note(v.why)}
    ${stages(k)}
    ${note('Скидка по '+savings+' мон. '+v.materials)}
    ${s.end||s.t>5?'':C('plot.'+k,'Разметить '+cost(advance,true),'btn teal sm','Отдать задаток и занять единственный отвод.',error)}
    </div></article>`
}
function future(){
  return 'Если к зиме в стане останутся хотя бы четыре вкладчика, землемер закрепит за ними общую землю. Иначе он оставит только временную грамоту.'
}
export function landOffice(){
  const d=s.deed
  if(!d){
    const t=s.t
    return modal('Книга землемера · один участок','Первый отвод',
      `<div class="row plot-speech">${face(31,68)}
        <div>${label('Кеппо · землемер')}
          <p>«Перед первым снегом в землю войдут последние колья. Дадите мне одно место для общей записи?»</p>
        </div></div>
        ${aside(t>5||s.end?'Срок подачи истёк. Для сохранения семейного двора отвод не требуется.':
          'Разметка в октябре стоит '+advance+' мон. и одну встречу. Этот задаток входит в цену. Все три постройки откроются не раньше 1 ноября. Выбрать можно одну.','teal','scroll')}
        ${!s.end&&t<=5?note('Артель готова уступить до '+(savings*maxParts)+' монет. Чем чаще ей помогают местные, тем дешевле выйдет стройка. Вернитесь сюда и заплатите остаток до конца 10 ноября, иначе задаток пропадёт. Содержание обойдётся в 3 монеты за декаду. Двор можно сохранить и без отвода.'):''}
        ${plotIds.map(selectPlot).join('')}
        ${note(future())}`,
      small('open:neighbors','Вкладчики · '+residents(s).length)+B('close','Закрыть','btn primary'),'wide')
  }
  const k=d.plot,v=plots[k]
  const opened=d.opening>=0,paid=d.paid>=0,failed=!paid&&(s.t>6||s.end)
  const n=paid?d.unlocked:gathered(s,k),rest=costLeft(s,k)
  const degree=opened?landGrade(d.xp):0
  const owners=residents(s).length
  const title=opened?'Действует · '+levels[degree]:failed?'Отвод утрачен':paid?'Открытие 1 ноября':'Колья на месте'
  return modal('Первый отвод · '+title,v.title,
    `<article class="plot-card standalone">${detail(k)}<div>
      ${label('Размечено · '+shortDate(d.ordered))}
      <p>${v.why}</p>
      ${note(opened?'Содержание +3 мон. за декаду.':paid?'Артель за работой.':failed?'Артель увезла материалы. Задаток не вернут.':'Оплата без дополнительной встречи. После открытия содержание +3 мон. за декаду.')}
    </div></article>
    <div class="metrics tight">${metric('Внесли',d.cost)}${metric('Скидка',n*savings)}
      ${metric('Остаток',paid||failed?'—':rest)}${metric('Вкладчики',owners+' / 4')}</div>
    ${!opened&&!paid&&!failed?`
      ${aside('<b>Внести по 10 ноября · '+rest+' мон.</b><br>Свободно '+freeCash(s)+' мон. Если пропустить срок, потеряем задаток и 5 доверия жителей.',s.t===6?'warn':'teal','clock')}
      ${sub('Местные берут часть работ на себя',chip(n+' / '+maxParts))}
      ${bar(n,maxParts)}
      ${note('Скидка по '+savings+' мон. '+v.materials+' После расчёта новые скидки не действуют.')}
      ${s.t<6?note('Можно заплатить сразу или дать двору ещё поработать. Открытие в любом случае 1 ноября.'):note('Откроется сразу после оплаты.') }`:''}
    ${sub('Опыт и возможности',opened?chip(degree===3?'Мастерство':d.xp+' / '+(degree===1?3:7),'ok'):'' )}
    ${opened?bar(d.xp,degree===1?3:7,'gold'):''}
    ${note(v.practice+' Новая ступень при 3 и 7 очках.')}
    ${stages(k,degree)}
    ${s.end?aside(townOutcome(s),'teal','home'):note(future())}`,
    small('open:neighbors','Книга вкладчиков')+
      (!paid&&!failed?C('deed','Оплатить остаток '+cost(rest),'btn primary','Внести окончательный расчёт артели.',paymentProblem(s)):
        B('close','Вернуться','btn primary')),'medium')
}
export function landMessage(){
  const d=s.deed
  if(s.end||s.t<3||s.t>6||d&&d.paid>=0||!d&&s.t>5)return ''
  return d?
    B('open:plot',I('home',19)+'<span class="grow"><b>'+plots[d.plot].title+'</b><small>Остаток '+costLeft(s,d.plot)+' мон. по 10 ноября</small></span>'+I('chevron',15),'rowbtn bulletin'+(s.t===6?' urgent':'')):
    B('open:plot',I('home',19)+'<span class="grow"><b>Разметить участок</b><small>До конца октября · один отвод земли</small></span>'+I('chevron',15),'rowbtn bulletin')
}
export function landReminder(){
  if(s.t===6&&s.deed&&s.deed.paid<0)return aside('Закроете эту декаду без расчёта — потеряете 20 монет задатка и отвод. '+small('open:plot','К землемеру'),'warn','home')
  if(s.t===5&&!s.deed)return aside('Заканчивается срок отвода. Без разметки общая стройка осенью не состоится. '+small('open:plot','Посмотреть участки'),'teal','home')
  return ''
}
export function fateOfStreet(){
  const d=s.deed
  return `${sub(d&&openAny(s)?plots[d.plot].title:'Общая земля',small('open:plot','К землемеру'))}
    <article class="plot-card standalone">${d&&openAny(s)?detail(d.plot):face(31,65)}<p>${townOutcome(s)}</p></article>`
}