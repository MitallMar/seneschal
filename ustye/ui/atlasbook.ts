import type { Preview, State } from '../sim/types'
import { byClimate, chartDifferences, charts, type Chart } from '../sim/atlasbook'
import { axes, levels, modes, risks } from '../sim/data'
import { d10, numberWord, plus, shortDate, sum, team } from '../sim/core'
import { atlas, siteName, tideText, weather } from '../sim/maze'
import { traceLabel } from '../sim/traces'
import { s, run } from './state'
import { B, I, aside, bonus, chip, modal, more, note, pct, small, split, sub, words } from './common'
import { localAir } from './cavern'
import { frame } from './below'

let book:{source:State;list:Chart[]}|undefined
function history(){
  if(!book||book.source!==s)book={source:s,list:charts(run,s)}
  return book.list
}
const marks:Record<string,[string,string,string]>={
  calm:['calm','sun','M12 2V5M12 19V22M2 12H5M19 12H22M5 5L7 7M17 17L19 19M5 19L7 17M17 7L19 5M8 12a4 4 0 1 1 8 0 4 4 0 1 1-8 0'],
  dew:['wet','drop','M12 2Q5 11 5 15a7 7 0 0 0 14 0Q19 11 12 2ZM9 15Q9 18 12 18'],
  mist:['dark','fog','M6 4H18M2 9H14M8 14H22M4 19H17'],
  turn:['move','shift','M4 8Q10 1 19 6L20 9M15 9H20V4M20 16Q13 23 5 18L4 15M9 15H4V20'],
  crack:['fire','stone','M14 2 9 10 14 12 8 22M4 4 5 8M18 15 21 18M19 6l1-2M3 16l2-2'],
  lost:['wet','marks','M7 2v10M17 2v10M3 13Q7 9 12 13T21 13M3 19Q7 15 12 19T21 19'],
  ring:['move','sound','M5 8q-4 4 0 8M9 5Q2 12 9 19M15 5q7 7 0 14M19 8q4 4 0 8M12 10v4'],
  fire:['fire','hot','M10 22C-1 16 12 9 10 2Q16 5 16 12L19 9Q24 19 14 22Q16 17 12 14Q8 18 10 22Z'],
  rise:['wet','water','M12 15V2M6 8 12 2 18 8M3 16Q7 13 12 16T21 16M3 21Q7 18 12 21T21 21'],
  night:['dark','moon','M20 15A9 9 0 1 1 9 3A10 10 0 0 0 20 15ZM17 3V9M14 6H20']
}
const icon=(k:string)=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" aria-hidden="true"><path d="${marks[k][2]}"/></svg>`
const sign=(k:string,more='')=>`<span class="swatch w-${marks[k][0]} ${more}">${icon(k)}</span>`
function matrix(days:Chart[],route:number,t:number){
  const count=days.length
  const head=days.map(x=>`<small class="${x.t===t?'focus':''}">${shortDate(x.t).split(' ')[0]}</small>`).join('')
  return `<div class="matrix">
    <div class="layer-row layer-months"><span>Декада</span>${['Сен','Окт','Ноя'].map((m,i)=>{
      const n=Math.min(3,count-3*i)
      return n>0?'<b style="grid-column:span '+n+'">'+m+'</b>':''
    }).join('')}</div>
    <div class="layer-row layer-dates"><span>До числа</span>${head}</div>
    ${atlas.filter(a=>days.some(d=>d.rows[a.id])).map(a=>{
      const id=a.id
      return `<div class="layer-row${id===route?' current':''}">
        <span>${levels[a.tier]} · ${a.name}</span>
        ${days.map(d=>{
          const p=d.rows[id],n=d.t
          if(!p)return '<i class="no-chart">·</i>'
          const seen=s.tales.filter(x=>x.route===id&&x.turn===n).length
          const label=siteName(id)+' · '+d10(n)+' · '+p.sign+' · запас '+(40+20*p.richness)+'%'+(seen?' · отчётов '+seen:'')
          return B('replace:layers.'+id+'.'+n,icon(p.weather)+(seen?'<em>'+seen+'</em>':'')+(p.anchor?'<i></i>':''),
            'swatch w-'+marks[p.weather][0]+(t===n&&route===id?' focused':''),label,'aria-label="'+label+'"')
        }).join('')}
      </div>`
    }).join('')}</div>`
}
const detail=(p:NonNullable<Chart['rows'][number]>)=>words([p.sign,(40+20*p.richness)+'%',p.permanent?'чернила':p.status.toLowerCase(),p.anchor?'закреплён':''])
function reading(day:Chart,next:Chart,id:number){
  const row=chartDifferences(day,next).summary.find(x=>x.q.id===id)
  const p=day.rows[id]!
  const links=p.approaches.map(y=>y.label+' · '+(y.label==='Сухая полка'?y.state.replace(/^(Открыт|Скрыт|Завален)$/,'$1а'):y.state).toLowerCase()).join('. ')
  const change=row?words([row.changes?numberWord(row.changes,'сдвиг','сдвига','сдвигов'):'',
    row.stock?'запас '+plus(row.stock)+' п. п.':'',row.ink?'ориентир вписан чернилами':'',
    row.fresh>0?'освежили лист':row.fresh<0?'лист устарел':'',...row.gates.map(z=>z.label+' · '+(z.closed?'закрыт':'открыт')+(z.label==='Сухая полка'?'а':''))]):''
  const tales=s.tales.flatMap((x,i)=>{
    if(x.route!==id||x.begun!==day.t&&x.turn!==day.t)return []
    return [B('open:tale.'+i,`<span class="grow"><b>${team(s,x.team).name} · ${risks[x.result.kind]}</b>
      <small>${x.begun!==x.turn?shortDate(x.begun)+' → ':''}${shortDate(x.turn)} · ${modes[x.order].name} · ${x.result.danger.name}</small></span><b>${x.gross}</b>${I('chevron',13)}`,'rowbtn')]
  })
  const waiting=s.teams.filter(g=>g.active?.turn===day.t&&g.active.route===id).map(g=>g.name)
  const hint=weather[p.weather]
  const then=next===day?'':split('Последний лист','<b>'+detail(row!.q)+'</b>','fact')+
    (change?note(change):note('За это время ни запас, ни ход заметно не изменились.'))
  return `<div class="layer-reading">
    <div class="chart-picture">${frame(id)}${localAir(p.weather,id)}<div>${sign(p.weather)}${tideText[day.tide]}</div></div>
    ${sub(siteName(id),chip(shortDate(day.t)))}
    ${split('По листу','<b>'+detail(p)+'</b>','fact')}
    ${note(hint.detail+' '+(bonus(hint.mod)?'К требованиям · '+bonus(hint.mod)+'.':''))}
    ${links?note(links):''}
    ${p.trace?note('След · '+traceLabel[p.trace.code]+' · '+team(s,p.trace.team).name):''}
    ${then}
    ${tales.join('')}
    ${waiting.length?note('Ещё в пути · '+waiting.join(', ')):''}
  </div>`
}
export function layers(route:number,t:number){
  const days=history(),now=days.at(-1)!
  if(!now.rows[route])route=now.rows.find(x=>x)?.id??0
  if(!days[t]?.rows[route]){
    const prior=s.tales.filter(x=>x.route===route&&x.begun<now.t).at(-1)
    t=prior?.begun??(days[now.t-1]?.rows[route]?now.t-1:now.t)
  }
  const picked=days[t]||now
  const summary=chartDifferences(picked,now)
  return modal('Картографическая · '+d10(picked.t),'Сверка листов',
    `<div class="chart-layout"><div>
      ${matrix(days,route,t)}
      ${note('Выберите знак на пересечении участка и срока. Маленькая цифра показывает число отчётов к этой барке. Пустая клетка означает, что листа ещё не было.')}
      ${now!==picked?aside('С тех пор · новых участков '+summary.newPaths.length+', со сдвигами '+summary.shifted.length+', переходов закрылось '+summary.closed.length+'.','teal','map'):''}
      ${more('Как читать листы',note('Каждая колонка показывает состояние после распоряжений перед выходом. Новое место, открытое при возвращении, появится на следующем листе. Переходы даны для двух человек. У больших отрядов бывает тесно.')+
        '<div class="map-key">'+[...new Set(days.flatMap(d=>d.rows.flatMap(p=>p?[p.weather]:[])))].map(k=>'<div>'+sign(k)+weather[k].name+'</div>').join('')+'</div>')}
    </div>${reading(picked,now,route)}</div>`,
    small('open:path.'+route,'Участок сейчас')+(picked!==now?small('replace:layers.'+route+'.'+now.t,'Последний лист'):'')+
    B('close','Назад','btn primary'),'wide')
}
export function climateBars(v:Preview){
  const j=v.job
  if(j.signs.length<2&&!j.danger)return ''
  const data=byClimate(s,j)
  const rows=data.variants.filter(x=>x.allowed||x.current)
  return `<section class="weather-test">
    ${sub('Если ход сдвинется',chip('Итого '+data.clear+'%'))}
    ${note('Для той же группы с теми же вещами. Каждый ряд — десять возможных встреч в одном состоянии. В расчёт входят только отмеченные условия возвращения.')}
    ${rows.map(x=>{
      const problem=sum(x.weak)>0?axes[x.weak.indexOf(Math.max(...x.weak))]:''
      return `<div class="weather-line${x.allowed?'':' excluded'}">${sign(x.k)}
        <div class="grow">${split('<b>'+weather[x.k].name+'</b>',x.allowed?chip('К возврату','ok'):chip('Сейчас'))}
        <div class="weather-gauge" aria-hidden="true"><i style="width:${x.safe*10}%"></i><b style="width:${x.partial*10}%"></b><em style="width:${100-x.clear-x.injury}%"></em><u style="width:${x.injury}%"></u></div>
        <small>${words(['успех '+pct(x.clear),'срыв '+pct(x.injury),x.missing?'в т. ч. пропажа '+pct(x.missing):'',problem?'слабое место · '+problem.toLowerCase():''])}</small>
        </div></div>`
    }).join('')}
    ${note('Зелёный — полный груз, светло-зелёный — часть, серый — отход или пустой рейс, красный — травма или пропажа.')}
  </section>`
}
export function shiftNote(v:Preview,key:string){
  const j=v.job
  if(v.hold||v.stop||j.signs.length<2)return ''
  const a=byClimate(s,j).valid
  if(a.length<2)return ''
  const low=Math.min(...a.map(x=>x.clear)),high=Math.max(...a.map(x=>x.clear))
  const severity=Math.max(...a.map(x=>x.injury))
  const hint=low===high?'Успех '+pct(low):'Успех от '+pct(low)+' до '+pct(high)
  return B('open:'+key,I('wave',16)+'<span class="grow"><b>В пути сменится ход</b><small>'+hint+
    (severity?' · срыв до '+pct(severity):'')+'</small></span>'+I('chevron',15),'rowbtn shift-note')
}
