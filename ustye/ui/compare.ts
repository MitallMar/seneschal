import type { State, Preview } from '../sim/types'
import { evening } from './insight'
import { act } from '../sim/game'
import { compare, type PlanOption } from '../sim/compare'
import { freeCash, gear, meetLeft, plus, team } from '../sim/core'
import { modes } from '../sim/data'
import { siteName } from '../sim/maze'
import { ledger, lineUp } from '../sim/travel'
import { wares } from '../sim/shops'
import { upkeep } from '../sim/town'
import { base, s, ui, routes } from './state'
import { draftPending, proposed } from './route'
import { B, I, aside, chip, empty, expected, item, modal, more, note, pct, small, split, sub, tally, three, words } from './common'

const chances=(p:Preview)=>p.stop?chip('Отказ','risk'):p.hold?chip(p.hold):
  `<b class="positive">${pct(p.clear)}</b> <b class="${p.injured?'negative':''}">${pct(p.injured)}</b>`
const changes=(a:number,b:number,invert=false)=>
  `<span class="${a===b?'':(b>a)!==invert?'positive':'negative'}">${b}${a===b?'':' ('+plus(b-a)+')'}</span>`
function compareLine(before:Preview,x:PlanOption,index:number,id:number,drop:number){
  const v=x.view
  const p=before.stop
  const trend=v.stop?'':p?'gain':v.clear>before.clear||v.injured<before.injured?'gain':v.clear<before.clear?'decline':''
  const value=x.commands[0].startsWith('day.')?'Личный день':words([x.visit>0&&I('quill',14)+' '+x.visit,x.fee&&x.fee+' мон.'||''])||'Без платы'
  const word=x.commands[0].startsWith('day.word.')
  const impact=word?evening(s,act(s,x.commands[0]),id):''
  return B('fit:'+id+'.'+drop+'.'+index,
    `<div class="change-desc">
       ${x.item?item(x.item,34):I(x.group==='aid'?'aid':'group',22)}
       <span><b>${x.title}</b><small>${x.details}</small>${impact?'<small>'+impact+'</small>':''}</span></div>
     <div class="fit-score">
       <div>${chances(v)}</div>
       <small>${v.job.forecast.map((n,i)=>changes(before.job.forecast[i],n)).join(' / ')}</small>
     </div>
     <div class="take"><b>${value}</b>${I('chevron',14)}</div>`,'fit-row '+trend,
     v.stop||'Применить только эту меру. Успех '+pct(v.clear)+' · срыв '+pct(v.injured)+' · в том числе потеря связи '+pct(v.risk)+'.')
}
export function evaluation(id:number,drop:number){
  const g=team(s,id)
  const copied=ui.selected===id?proposed(g):g
  return compare(s,copied,drop)
}
export function fitting(id:number,drop=-1){
  const g=team(s,id)
  const {before,list,carried}=evaluation(id,drop)
  const j=before.job
  const noSlot=carried.length>=3&&!carried.some(x=>x.id===drop)
  const score=(v:Preview)=>v.stop?-1:v.clear-v.injured-v.risk
  const improves=(x:Preview)=>!x.stop&&(before.stop||x.clear>before.clear||x.injured<before.injured||x.risk<before.risk)
  const sorted=list.map((x,i)=>({x,i})).sort((a,b)=>score(b.x.view)-score(a.x.view)||a.x.fee-b.x.fee)
  const gains=sorted.filter(({x})=>improves(x.view))
  const rest=sorted.filter(({x})=>!improves(x.view))
  const rows=(r:typeof sorted)=>r.map(({x,i})=>compareLine(before,x,i,id,drop)).join('')
  const fixed=aside(`<b>Сейчас</b> · ${three(j.forecast)} · ${before.stop||before.hold||
    'успех '+pct(before.clear)+', срыв '+pct(before.injured)+', в том числе потеря связи '+pct(before.risk)}`,'teal')
  return modal(words([g.name,siteName(j.route),modes[j.order].name]),g.active?'Помощь в пути':'Сравнить подготовку',
    `${fixed}
    ${carried.length?`${sub(noSlot?'Выберите вещь для замены':'Что оставить в кладовой',drop>=0?small('change:'+id+'.-1','Сбросить'):'')}
      <div class="row wraps exchange">
        ${carried.map(x=>x.shared?chip(wares[x.good].n+' · складчина','ok'):B('change:'+id+'.'+(x.id===drop?-1:x.id),item(x.good,31)+' '+wares[x.good].n,'btn soft sm'+(drop===x.id?' chosen':''))).join('')}
      </div>`:''}
    ${list.length?`<p class="note">Нажмите на строку, чтобы применить и оплатить одно изменение. Старший может согласиться и на опасный выход.</p>
      ${sub(gains.length?before.stop?'Получат согласие старшего':'Выше успех или ниже риск':'Доступные меры','<small>Успех / срыв</small>')}
      ${rows(gains)}
      ${rest.length&&gains.length?more('Другие варианты · '+rest.length,rows(rest)):rows(rest)}`:empty(noSlot?'Полный комплект. Выберите, что снять для замены.':'На эту декаду нет доступных мер. Попробуйте другую цель или смените темп.')}
    ${note('В списке только доступные сейчас меры. Нижняя строка чисел показывает путь, защиту и вынос. При отказе старший не начнёт выход. Прогноз не учитывает последующих изменений.')}`,
    split('<b>'+freeCash(s)+' мон.</b>','Встреч · '+meetLeft(s))+
    (g.active?'':small('stock:'+g.id,'Кладовая'))+
    (g.type==='free'?'':small('open:patrons.'+id,'Именные вещи'))+
    B('close',g.active?'К гонцу':'Вернуться','btn primary'),'wide')
}
const basic=(world:State)=>{
  const outcome=ledger(world)
  return [world.cash,freeCash(world),meetLeft(world),upkeep(world)+outcome.fees+(world.policy==='audit'?3:0),
    Math.round(outcome.likely/25*10)/10,Math.round(outcome.likely*.06*10)/10]
}
export function planComparison(){
  const orig=basic(base),now=basic(s),old=lineUp(base)
  const rows=['Касса сейчас','Свободное серебро','Осталось встреч','Основные расходы','Среднее в план','Среднее в кассу']
  return `<div class="comparison-table">
    <div><b>Декада</b><b>Утром</b><b>Сейчас</b><b>Разница</b></div>
    ${rows.map((n,i)=>{
      const change=Math.round((now[i]-orig[i])*10)/10
      const diff=i===3?`<span class="${change<0?'positive':change>0?'negative':''}">${plus(change)}</span>`:tally(change)
      return `<div><span>${n}</span><b>${orig[i]}</b><b>${now[i]}</b><b>${diff}</b></div>`
    }).join('')}</div>
    ${routes.map(r=>{
      const was=old.find(y=>y.g.id===r.g.id)
      const show=(a:typeof r,world:State)=>`<div><span>${expected(a.g)}</span>
        <small>${modes[a.g.order].name} · вещей ${gear(world,a.g).length}</small>
        <span>${chances(a.view)}</span></div>`
      return `<div class="team-cmp"><b>${r.g.name}</b>${was?show(was,base):'<span>Новый отряд</span>'}${show(r,s)}</div>`
    }).join('')}
    ${note('Слева поручения в начале декады. Справа то, что вы подтвердили. Под заданием указаны успех и срыв. В средние доли включены только возвращения к ближайшей барке.')}`
}
export function changesPane(){
  return modal('До печати','Как изменился план',planComparison()+more('Что считается основным расходом',
    note('Содержание, походные припасы и вторые весы. Стоимость снабжения уже вычтена из кассы. Выплаты по договорам и особые события в эти строки не входят.')),
    B('open:meetings','Распоряжения','link')+B('close','Назад','btn primary'),'medium')
}
export function undecided(){
  const g=team(s,ui.selected)
  if(!g||!draftPending())return ''
  const p=proposed(g)
  return aside('<b>У отряда «'+g.name+'» остался черновик</b><br>Вы смотрели «'+expected(p)+'». Выйдут по прежнему плану · '+expected(g)+
    ' ('+modes[g.order].name.toLowerCase()+'). '+small('plan:'+g.id,'Вернуться к выбору'),'warn','map')
}
