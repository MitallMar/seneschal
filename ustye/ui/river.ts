import type { RiverDay } from '../sim/river'
import { riverbook } from '../sim/river'
import { d10, mark, plus, shortDate } from '../sim/core'
import { months, risks } from '../sim/data'
import { siteName } from '../sim/maze'
import { s } from './state'
import { B, I, bar, chip, face, metric, modal, note, optionsOf, small, split, sub } from './common'

const names=['Взнос','Касса','Люди','Выходы']
const labels=[['Внесли','План месяца'],['В сундуке','Долг'],['В стане','Мест'],['Успехи','Срывы']]
const legend=[
  'План накопительный. Ступень показывает, сколько должно быть внесено к концу месяца.',
  'Остаток после расчёта. Серебро, взятое в долг, есть в кассе до возврата аванса.',
  'Искатели в стане и доступные им места к вечеру. Прибывшие утром войдут в следующий расчёт.',
  'Считаем по дате исхода. Успехом считается и частичный груз. Срыв означает травму или пропажу. Отступления и пустые выходы в эти две линии не входят.'
]
const replace=(i:number,tab:number)=>'replace:river.'+i+'.'+tab
const digits=(x:RiverDay,tab:number)=>[
  [x.r.levy,x.r.quota],[x.r.cash,x.r.debt],[x.r.folk,x.r.rooms],[x.wins,x.falls]
][tab]
const buttonName=(t:number,tab:number,v:number[])=>d10(t)+' · '+labels[tab][0]+' '+v[0]+' · '+labels[tab][1]+' '+v[1]
function plot(rows:RiverDay[],selected:number,tab:number){
  const values=rows.map(d=>digits(d,tab))
  const monthsPlan=Array.from({length:9},(_,i)=>mark(s,i))
  const blue=values.map(v=>v[0]),rust=tab===0?monthsPlan:values.map(v=>v[1])
  const highest=Math.max(2,...blue,...rust)
  const step=highest>=100?20:highest>20?5:highest>5?2:1
  const cap=step*Math.ceil(highest/step)
  const y=(n:number)=>Math.round(92-80*n/cap)
  const make=(a:number[],ladder=false)=>a.map((v,i)=>!i?'M50 '+y(v):
    ladder?'H'+(100*i)+'V'+y(v)+'H'+(100*i+50):'L'+(100*i+50)+' '+y(v)).join(' ')
  const line=make(blue)
  return `<div class="river-chart">
    <div class="river-key"><b>${labels[tab][0]} · ${blue[selected]}</b><span>${labels[tab][1]} · ${rust[selected]}</span></div>
    <div class="river-plot">
      <div class="river-y">${[cap,Math.round(cap/2),0].map(v=>'<span style="top:'+y(v)+'%">'+v+'</span>').join('')}</div>
      <svg viewBox="0 0 900 100" preserveAspectRatio="none" aria-hidden="true">
        <path d="M0 12H900M0 ${y(Math.round(cap/2))}H900M0 92H900M300 4V99M600 4V99" vector-effect="non-scaling-stroke" fill="none" stroke="#bcaa8c91"/>
        <path d="${line}V92H50Z" fill="#2877611c"/>
        <path d="${make(rust,!tab)}${tab?'':'H900'}" vector-effect="non-scaling-stroke" fill="none" stroke="#a46333" stroke-width="2" stroke-dasharray="5 4"/>
        <path d="${line}" vector-effect="non-scaling-stroke" stroke-linecap="round" stroke-linejoin="round" fill="none" stroke="#1b6658" stroke-width="2.7"/>
      </svg>
      <div class="river-grid">${monthsPlan.map((_,t)=>{
        const date=t%3*10+10
        const diamonds=tab&&values[t]||!tab&&t%3===2?'<i style="top:'+y(rust[t])+'%"></i>':''
        if(!values[t])return '<div>'+diamonds+'<small>'+date+'</small></div>'
        const name=buttonName(t,tab,values[t])
        return B(replace(t,tab),diamonds+'<span style="top:'+y(blue[t])+'%"></span><small>'+date+'</small>',
          t===selected?'on':'',name,'aria-label="'+name+'" aria-pressed="'+(t===selected)+'"')
      }).join('')}</div>
      <div class="river-months">${months.map(m=>'<span>'+m+'</span>').join('')}</div>
    </div>
    </div>`
}
function highlights(day:RiverDay,tab:number){
  const {r}=day
  const stats=[
    [['Добыча',r.posted],['В план',plus(day.delivered)],['Доводка',plus(day.gains)],['Недобор',day.leaks]],
    [['Приход',plus(day.received)],['Расход',plus(-day.paid)],['Разница',plus(r.delta)],['Из неё по ссудам',plus(day.loans)]],
    [['Свободно мест',r.rooms-r.folk],['Вкладчики',r.city.owners],['Отряды',r.teams],['На договоре',r.stayed]],
    [['Донесения',day.tales.length],['Пропажи',day.tales.filter(x=>x.result.kind==='lost').length],['Травмы',day.hurt],['Погибли',day.dead]]
  ][tab]
  const hint=['Доводка и недобор уже учтены в добыче. Последняя колонка ниже показывает вклад за всю осень до этой даты.',
    'В приходе и расходе учтены авансы и возвраты. В долг входит также плата за каждый аванс.',
    'Свои, вольные и сезонные группы пользуются одним постоем. Частные дома увеличивают число мест.',
    'Ранения и гибель записаны в день происшествия или спасения. Поиск может закончиться позже пропажи.'][tab]
  return `<div class="metrics tight">${stats.map(([a,b])=>metric(a,b)).join('')}</div>${note(hint)}`
}
function boats(x:RiverDay){
  if(!x.boats.length)return note('К этой барке отчётов о выходах ещё нет.')
  return `${sub('Взнос по отрядам',chip('Всего · '+x.r.levy))}
    <div class="river-fleet">
      <div><small>Последний выход</small><small>За 10 дней</small><small>С начала</small></div>
      ${x.boats.map(q=>{
        const z=q.route
        return B('open:tale.'+q.index,
          `<span class="row">${face(q.lead,34)}<span class="grow"><b>${q.name}</b>
            <small>${shortDate(z.turn)} · ${siteName(z.route)} · ${risks[z.result.kind]}</small>
            <small>Успехов ${q.wins} из ${q.days} · срывов ${q.accidents}</small></span></span>
           <b>${q.active?plus(q.here):'—'}</b><span><b>${q.total}</b>${bar(q.total,x.r.levy)}</span>`,'','Открыть последнее донесение к этой дате')
      }).join('')}
    </div>`
}
export function river(t:number,tab:number){
  const rows=riverbook(s)
  if(!rows[t])t=rows.length-1
  if(!names[tab])tab=0
  const x=rows[t]
  if(!x)return modal('Барки','Осень по декадам',note('Первый расчёт появится 10 сентября.'),B('close','Закрыть','btn soft'))
  return modal('Счета двора · к '+shortDate(t),'Осень по декадам',
    optionsOf(names.map((k,i)=>[replace(t,i),k]),replace(t,tab),'river-tabs')+
    plot(rows,t,tab)+note(legend[tab])+
    split('<h3>'+d10(t)+'</h3>',small('open:report.'+t,'Сводка '+I('arrow',14)),'river-day')+
    highlights(x,tab)+boats(x),
    small('open:past.'+t,'Что, если бы…')+B('open:land.'+(t+1),'Стан','btn soft')+B('close','Назад','btn primary'),'medium')
}
export const riverLink=()=>s.reports.length?B('open:river',I('book',16)+' Осень по декадам','btn soft sm','Взнос, касса, жильё и цена риска'):''
