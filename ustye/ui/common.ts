import type { Good, Site, Team, Three } from '../sim/types'
import { folk, levels, modes, tenure, axes } from '../sim/data'
import { activeFolk, harmony, minmax, person, plus, shortDate, workers } from '../sim/core'
import { sites, sell, wares } from '../sim/shops'
import { atlas, siteName } from '../sim/maze'
import { kinName } from '../sim/heritage'
import { quality } from '../sim/forecast'
import { options } from '../sim/people'
import { soon } from '../sim/town'
import { s, ui, routes } from './state'
import { icon as I } from './icons'

export { I }
export type Act=string
export const esc=(a:unknown)=>String(a).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;')
export const words=(values:(string|number|undefined|null|false)[],sep=' · ')=>
  values.filter(x=>x!==''&&x!==false&&x!=null).join(sep)
export const pct=(n:number)=>Math.round(n)+'%'
export const tip=(text:string)=>text?` data-tip="${esc(text)}"`:''
export const B=(action:Act,label:string,cls='',help='',attrs='')=>
  `<button type="button" class="${cls}" data-a="${esc(action)}"${tip(help)}${attrs?' '+attrs:''}>${label}</button>`
export const C=(cmd:string,label:string,cls='',help='',reason='')=>
  B(reason?'why:'+reason:'do:'+cmd,label,cls+(reason?' muted-btn':''),reason||help,reason?'aria-disabled="true"':'')
export const IB=(a:Act,ic:string,help:string,cls='',size=19)=>
  B(a,I(ic,size),'ico '+cls,help,`aria-label="${esc(help)}"`)
export const small=(a:Act,label:string,cls='',help='')=>B(a,label,'link '+cls,help)
export const chip=(label:string|number,cls='',message='')=>`<span class="chip ${cls}"${tip(message)}>${label}</span>`
export const rnk=(level:number)=>`<span class="rank">${levels[level]||level}</span>`
export const label=(title:string,more='')=>`<div class="label">${title}${more?'<span>'+more+'</span>':''}</div>`
export const split=(a:string,b:string,cls='')=>`<div class="split ${cls}"><div>${a}</div><div>${b}</div></div>`
export const h=(title:string,more='',cls='')=>`<div class="split heading ${cls}"><h3>${title}</h3>${more}</div>`
export const sub=(title:string,more='')=>`<div class="split subhead"><h4>${title}</h4>${more}</div>`
export const aside=(text:string,cls='',i='')=>`<div class="callout ${cls}">${i?I(i,20):''}<div>${text}</div></div>`
export const note=(text:string)=>`<p class="note">${text}</p>`
export const count=(n:number,bad=false)=>n?`<span class="count${bad?' red':''}">${n}</span>`:''
export const tally=(value:number)=>`<span class="${value>0?'positive':value<0?'negative':''}">${plus(value)}</span>`
export const cost=(n:number,meet=false)=>`<span class="cost">${meet?I('quill',15):''}${n}${I('coin',15)}</span>`
export const bar=(n:number,limit:number,cls='',hint='',shadow=0)=>`<span class="meter ${cls}"${tip(hint)}><i style="width:${minmax((n+shadow)/Math.max(1,limit)*100,0,100)}%"></i><b style="width:${minmax(n/Math.max(1,limit)*100,0,100)}%"></b></span>`
export const metric=(title:string|number,value:string|number,msg='',cls='')=>
  `<div class="metric ${cls}"${tip(msg)}><small>${title}</small><strong>${value}</strong></div>`
export const more=(title:string,inside:string,cls='',opened=false)=>`<details class="${cls}"${opened?' open':''}><summary>${I('chevron',15)}${title}</summary>${inside}</details>`
export const empty=(text:string,button='')=>`<div class="empty">${text}${button}</div>`
export const optionsOf=(pairs:string[][],active:string,cls='')=>`<div class="options ${cls}">${pairs.map(([key,title,help])=>
  B(key,title,key===active?'chosen':'',help,`aria-pressed="${key===active}"`)).join('')}</div>`
export const modal=(eyebrow:string,title:string,body:string,footer='',wide='')=>
  `<section class="pane ${wide}"><header>${ui.modals.length>1?IB('close','back','Назад'):''}<div><small>${eyebrow}</small><h2 id="modalHead">${title}</h2></div>
  ${IB('dismiss','close','Закрыть','close')}</header><div class="pane-body">${body}</div>${footer?'<footer>'+footer+'</footer>':''}</section>`
export const face=(id:number,sz=44,cls='')=>{
  if(id<0)return `<span class="face ${cls}" style="--sz:${sz}px">${I('group')}</span>`
  const k=[1,3,7,13,14,15,17,19,25,27,29,30,31,32,33,34].indexOf(id)
  const p=k<0?id%8:k%8
  const src=k>=0?(k<8?'kin-a':'kin-b'):id<8?'05-lica':id<16?'faces-b':id<24?'faces-c':'faces-d'
  return `<span aria-hidden="true" class="face ${cls}" style="--sz:${sz}px;${[7,19,25,27,31,34].includes(id)?'transform:scaleX(-1);':''}background-image:var(--a-${src});background-position:${p%4*100/3}% ${Math.floor(p/4)*100}%"></span>`
}
export const art=(stem:string,cls='',alt='')=>`<div class="art ${cls}" style="background-image:var(--a-${stem})"${alt?' role="img" aria-label="'+esc(alt)+'"':' aria-hidden="true"'}></div>`
export const siteIcon:Record<Site,string>={
  office:'scroll',inn:'inn',homes:'home',forge:'smith',lab:'flask',loom:'scissors',clinic:'aid',yard:'sword',market:'cash',bath:'cup'}
export const siteImage=(site:Site,cls='')=>{
  const n=['forge','lab','loom','clinic','market','yard','bath','inn','office'].indexOf(site)
  return n<0?art('02-dvor','business homes '+cls):`<div class="art business ${cls}" style="background-image:var(--a-business);background-position:${n%3*50}% ${Math.floor(n/3)*50}%"></div>`
}
export const item=(good:Good,sz=52)=>{
  const n=sell.indexOf(good)
  return `<span class="relic" style="--sz:${sz}px;background-image:var(--a-goods);background-position:${n%3*50}% ${Math.floor(n/3)*100}%" role="img" aria-label="${wares[good].n}"></span>`
}
export const three=(numbers:Three,sign=false)=>`<span class="three">${numbers.map((n,i)=>
  `<span class="axis a${i}"${tip(axes[i])}>${I(['map','shield','box'][i],14)} ${sign?plus(n):n}</span>`).join('')}</span>`
export const bonus=(value:Three)=>words(value.map((n,i)=>n?axes[i]+' '+plus(n):''))
export const skillsAvailable=()=>s.master.points+Number(s.master.level>=3&&!s.master.talent)
export const schoolCount=()=>sites.filter(id=>soon(s.street[id])).length
export const applicants=()=>s.folks.filter(p=>p.status==='loose')
export const crewInfo=(g:Team)=>words([tenure[g.type],g.members.length+' чел.',harmony(s,g.members)+'% вместе'])
export const troop=(g:Team,limit=5,sz=30)=>`<span class="troop">${g.members.slice(0,limit).map(id=>face(id,sz,person(s,id).injured?'sick':'')).join('')}
  ${g.members.length>limit?'<b>+'+(g.members.length-limit)+'</b>':''}</span>`
export const expected=(g:Team)=>g.missing?'Не вернулись':g.gone?'Ушли':g.active?'Внизу до '+shortDate(g.active.due):
  ['train','rest'].includes(g.order)?modes[g.order].name:siteName(g.route)
export const urgent=(g:Team)=>{
  const x=routes.find(x=>x.g.id===g.id)?.view
  return !!(g.missing||x?.stop||x?.hold||x?.risk||workers(s,g).some(p=>options(s,p).asks.length&&p.wait>1))
}
export const shortTeam=(g:Team,act='team:'+g.id)=>{
  const view=routes.find(x=>x.g.id===g.id)?.view
  const stopped=view?.stop||view?.hold||g.missing
  return B(act,`${face(g.lead,44)}<span class="grow"><b>${g.name}</b> <small>${tenure[g.type]} · ${activeFolk(s,g).length}/${g.members.length}</small>
    <span class="minor">${expected(g)}</span></span>
    ${stopped?I('caution',19):view&&view.trials.length?chip(pct(view.clear),view.clear<60?'risk':'ok','Вернутся с добычей'):I('chevron',16)}`,
    'rowbtn team-link'+(urgent(g)?' urgent':''),view?.stop||view?.hold||crewInfo(g))
}
export const skillRow=(id:number)=>{
  const p=person(s,id),d=folk(id)
  return `<span class="compact-hero">${face(id,45,p.injured?'sick':'')}<span><b>${s.names[d.id]}</b> ${rnk(p.level)}<small>${d.job} · ${kinName(id)}</small></span></span>`
}
export const attrLine=(id:number)=>{
  const p=person(s,id),d=folk(id)
  return `${three(p.skill)}<span class="minor">${words(['Сила '+p.power,'Снар. '+quality(p),'Рост '+d.grow])}</span>`
}
export const tierOf=(id:number)=>levels[atlas[id].tier]
