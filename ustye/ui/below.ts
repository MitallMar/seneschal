import type { Echo, Journey, Tale, Trace } from '../sim/types'
import { levels, modes, risks, turns } from '../sim/data'
import { shortDate, team } from '../sim/core'
import { atlas, siteName, waitTime } from '../sim/maze'
import { echoRule, traceAt, traceLabel, traceRule, trailNotes } from '../sim/traces'
import { localAir } from './cavern'
import { s } from './state'
import { B, I, aside, bonus, chip, modal, more, note, small, split, sub } from './common'

export function frame(id:number){
  const upper=id<4,n=id%4
  const ratio=upper?1.7778:n<2?1.452:1.248
  return `<span class="frame" style="aspect-ratio:${ratio};background-image:var(--a-${upper?'upper':'lower'});background-position:${n%2?99:1}% ${n<2?1:99}%"></span>`
}
export function vignette(id:number,mode='narrow',condition=s.routes[id].weather){
  return B('open:view.'+id,frame(id)+localAir(condition,id)+'<em>'+I('window',16)+'</em>','vignette '+mode,'Рассмотреть участок','aria-label="Рассмотреть · '+atlas[id].name+'"')
}
export function fullView(id:number){
  const a=atlas[id]
  return modal('Из зарисовок искателей · Ярус '+levels[a.tier],a.name,frame(id),
    note(a.text)+B('close','Назад','btn soft'),'landscape '+(id>=4?'lower':'upper'))
}
export const echoText=(x:Echo)=>echoRule(s,x)+' '+bonus(x.card.mod)+'. Стоимость '+(x.card.loot>0?'+':'')+x.card.loot+'.'
function previous(x:Trace|Echo){
  const index=s.tales.findIndex(t=>t.team===x.team&&t.turn===x.turn)
  return index>=0?small('open:tale.'+index,team(s,x.team).name+' · '+shortDate(x.turn)+' '+I('arrow',14)):''
}
function traceLine(x:Trace,route:number){
  return `<div class="footprint ${x.code==='noise'?'noisy':''}">
    ${split('<b>'+traceLabel[x.code]+(x.route===route?'':' · '+atlas[x.route].name)+'</b>',previous(x))}
    ${note(traceRule(x)+' Для выходов до '+shortDate(Math.min(x.expires,8))+' включительно.')}
  </div>`
}
export function echoBox(x:Echo){
  return aside(split('<b>Эхо у озера</b>',previous(x))+note(echoText(x))+
    (x.move==='repeat'?note('Проверьте другой подход или смените старшего.'):''),x.move==='repeat'?'warn':'teal','wave')
}
export function roadWarnings(j:Journey){
  const traces=j.trails.map(x=>traceLine(x,j.route)).join('')
  return traces+(j.echo?echoBox(j.echo):'')
}
export function briefWarnings(j:Journey){
  const marks=j.trails.map(t=>traceLabel[t.code])
  if(j.echo)marks.push(j.echo.card.name)
  if(j.danger)marks.push(j.signs.length===1?j.danger:'Ожидается сдвиг')
  if(!marks.length)return ''
  const severity=j.echo?.move==='repeat'||j.trails.some(t=>t.code==='noise')||!!j.danger
  return more(marks.join(' · '),(j.danger?note(j.signs.length===1?'Дозор услышал, как изменится ход. Прогноз уже учитывает сдвиг.':'До возвращения ход изменится. В расчёте учтены разные варианты.'):'')+
    roadWarnings(j),'prior-note'+(severity?' risk':''))
}
export function pocketNotes(x:Tale){
  if(!x.left||x.turn+waitTime(x.route)>=turns)return ''
  const n=s.tales.indexOf(x)
  const shared=s.tales.slice(0,n).some(a=>a.turn===x.turn&&a.route===x.route)
    ||s.tales.slice(n+1).some(a=>a.turn===x.turn&&a.route===x.route)
  return aside('<b>Для следующего выхода</b><br>'+trailNotes(s,x.left)+(shared?' На участке были другие группы. Сверьте, какой след остался на карте.':'')+
    (s.end?'':' '+small('open:path.'+x.route,'Проверить участок '+I('arrow',14))),'teal','map')
}
export function priorAt(id:number){
  const trace=traceAt(s,id)
  const list=s.tales.map((x,i)=>({x,i})).filter(y=>y.x.route===id).reverse()
  if(!list.length)return ''
  const first=list[0].x
  return `${trace?traceLine(trace,id):''}
    ${sub('Последний выход',small('open:tale.'+list[0].i,shortDate(first.turn)+' · '+team(s,first.team).name+' '+I('arrow',14)))}
    ${note(modes[first.order].name+' · '+first.result.danger.name+' · '+risks[first.result.kind]+'. На весах '+first.gross+'.')}
    ${id===7?note('Озеро запоминает голос старшего и последний подход вернувшихся. При следующем выходе два исхода из десяти зависят от того, повторите ли вы их.'):''}`
}
export function mapTrace(id:number){
  const x=traceAt(s,id)
  if(!x)return ''
  return `<span class="trace-icon ${x.code==='noise'?'bad':''}" aria-label="${siteName(id)} · ${traceLabel[x.code]}">${I(({noise:'caution',pack:'bag',rope:'link',marks:'map'})[x.code],12)}</span>`
}
export const traceHelp=(id:number)=>{
  const x=traceAt(s,id)
  return x?' · '+trailNotes(s,x):''
}
export function trailGuide(){
  return `${sub('Следы отрядов')}
    ${note('Начиная с III яруса слева от номера виден знак прошлого выхода. Учитывается последняя группа на участке. Подсказка действует при отправлении, даже если на обратном пути её смоет. Если тропа ведёт через отмеченный участок, польза или помеха перейдёт и на неё.')}
    <div class="track-guide">
      ${Object.entries({marks:'Успешная разведка · 20 дней',rope:'Вернулись с крючьями · 10 дней',noise:'Добыча до отказа · 20 дней',pack:'Отступление или травма · 10 дней'}).map(([k,desc])=>
        `<div>${chip(traceLabel[k as Trace['code']],k==='noise'?'risk':'ok')}<b>${desc}</b>${note(traceRule({code:k as Trace['code']}))}</div>`).join('')}
    </div>
    ${note('Если несколько вернулись в один день, гнёзда важнее насечек, затем учитываются крючья и тюки. Новый выход на участок сменит прежнюю обстановку. На VI ярусе есть и долгий след. Вода помнит голоса у Белой двери.') }`
}