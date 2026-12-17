import type { Run, State } from './types'
import { origins, policies, talents } from './data'
import { crews, idle, requireThat, team } from './core'
import { act, finish, maxCommands, play } from './game'
import { mail, pending } from './stories'
import { addresses, buyers } from './homes'
import { poolOptions } from './pool'
import { requestsForWord } from './vows'
import { requests } from './contracts'
import { artisans, sources } from './keepsake'
import { plotIds } from './plots'

export interface Pivot {
  at:State
  index:number
  command:string
  implicit:boolean
  choices:string[]
}
export interface Parallel {
  t:number
  original:State
  altered:State
}
export interface Stop {
  t:number
  command:string
  why:string
  before:State
}
export interface Retelling {rows:Parallel[];stop?:Stop}

export function through(run:Run,t:number):Run{
  requireThat(Number.isInteger(t)&&t>=0&&t<run.turns.length,'Разобрать можно только закрытую декаду.')
  return {version:run.version,start:{...run.start},turns:structuredClone(run.turns.slice(0,t)),draft:[]}
}
// List only options from the moment under discussion. For instance, an entrance
// discovered on the return trip cannot be proposed at the start of that trip.
function choices(s:State,cmd:string){
  const [op,a,b,c]=cmd.split('.')
  const party=team(s,+a)
  const list:string[]=[]
  switch(op){
  case 'reply':list.push(...mail.find(l=>l.id===a)!.list.map(ans=>'reply.'+a+'.'+ans.id));break
  case 'order':case 'offer':{
    const options=['light','work','seek']
    if(op==='order'){
      if(party.type==='house')options.push('press')
      options.push('train','rest')
    }
    const prefix=op+'.'+a+'.'
    list.push(...options.map(mode=>prefix+b+'.'+mode))
    const usual=['rest','train'].includes(c)?'work':c
    list.push(...s.routes.filter(p=>p.reveal&&p.id!==+b).map(p=>prefix+p.id+'.'+usual))
    break
  }
  case 'home':
    list.push(...addresses.map(k=>'home.'+k+'.'+b))
    list.push(...buyers(s,a as typeof addresses[number]).map(p=>'home.'+a+'.'+p.id))
    break
  case 'engrave':list.push(...artisans.flatMap(shop=>sources(s,+a).map(x=>'engrave.'+a+'.'+shop+'.'+x.route)));break
  case 'pool':list.push(...poolOptions(party).map(good=>'pool.'+a+'.'+good));break
  case 'vow':list.push(...requestsForWord(s).map(v=>'vow.'+v.who));break
  case 'path':list.push('path.'+a+'.'+(b==='one'?'two':'one'));break
  case 'plot':list.push(...plotIds.map(k=>'plot.'+k));break
  case 'study':list.push(...Object.keys(origins).map(k=>'study.'+k));break
  case 'talent':list.push(...talents.map(x=>'talent.'+x.id));break
  case 'method':list.push(...['relay','mentor','pack'].map(x=>'method.'+a+'.'+x));break
  case 'lead':list.push(...party.members.map(id=>'lead.'+a+'.'+id));break
  case 'tutor':case 'focus':list.push(...[0,1,2].map(n=>op+'.'+a+'.'+n));break
  case 'weight':list.push(...Object.keys(policies).map(k=>'weight.'+k));break
  case 'agree':list.push(...requests.filter(r=>r.month===Math.floor(s.t/3)).map(r=>'agree.'+r.id));break
  case 'counter':list.push('reference');break
  case 'reference':list.push('counter');break
  case 'rescue':list.push('rescue.'+a+'.'+(b==='1'?2:1));break
  case 'signal':list.push(...[0,1,2,3,...(party.active?.find?[4,5]:[])].map(n=>'signal.'+a+'.'+n));break
  case 'loan':list.push(...[5,10,15].map(n=>'loan.'+n));break
  }
  return list.filter(x=>x!==cmd)
}
export function pivots(run:Run,t:number):Pivot[]{
  let q=play(through(run,t))
  const orders=run.turns[t]
  const results:Pivot[]=[]
  for(const [index,command] of orders.entries()){
    results.push({index,at:q,command,implicit:false,choices:['',...choices(q,command)]})
    q=act(q,command)
  }
  if(orders.length<maxCommands){
    const add=(command:string,options=choices(q,command))=>{
      if(options.length)results.push({index:orders.length,at:q,command,implicit:true,choices:options})
    }
    for(const l of pending(q))if(l.due===t)add('reply.'+l.id+'.'+l.list.at(-1)!.id)
    const none=(prefix:string)=>!orders.some(cmd=>cmd.startsWith(prefix+'.'))
    for(const g of crews(q)){
      if(g.missing&&!g.missing.extra)add('rescue.'+g.id,['rescue.'+g.id+'.1','rescue.'+g.id+'.2'])
      if(g.active&&!g.active.aid)add('signal.'+g.id,choices(q,'signal.'+g.id+'.-1'))
      if(idle(g)&&g.type!=='free'&&none('order.'+g.id))add('order.'+g.id+'.'+g.route+'.'+g.order)
    }
    if(none('weight'))add('weight.'+q.policy)
  }
  return results
}
export function preferred(all:Pivot[]){
  const rank=(z:Pivot)=>{
    const op=z.command.split('.')[0]
    return (['signal','rescue','order','reply','plot','agree','weight','path'].indexOf(op)+1||20)+(z.implicit?9:0)
  }
  const first=all.slice().sort((a,b)=>rank(a)-rank(b))[0]
  return all.indexOf(first)
}
// A later numeric identifier might otherwise be silently reassigned to a new
// visitor, a different purchase or a rival letter. Stop at the first mismatch.
function checkTarget(a:State,b:State,cmd:string){
  const [op,n,k]=cmd.split('.')
  const crew=(id:number)=>{
    if(!Number.isInteger(id)||id<0)return
    const left=team(a,id),right=team(b,id)
    requireThat(left&&right&&left.name===right.name&&left.joined===right.joined,
      'На этот день отряд «'+(left?.name||'')+'» оказался в другом составе при дворе или ещё не появился.')
  }
  if(['order','backup','via','offer','signal','rescue','sign','lead','method','pool','pause'].includes(op))crew(+n)
  if(['move','buy','equip'].includes(op))crew(+k)
  if(op==='day'&&n==='word')crew(+k)
  if(op==='day'&&n==='craft'||op==='equip'){
    const id=op==='equip'?+n:+k
    const x=a.kit.find(v=>v.id===id),y=b.kit.find(v=>v.id===id)
    requireThat(x&&y&&x.good===y.good&&x.made===y.made&&x.shared===y.shared&&(!x.shared||x.owner===y.owner),'Той же вещи к этому сроку уже нет.')
  }
  if(op==='vow')requireThat(requestsForWord(a).find(x=>x.who===+n)?.other===requestsForWord(b).find(x=>x.who===+n)?.other,'После перемен просят о другом ведущем.')
  if(op==='pause')requireThat(a.pools.find(x=>x.team===+n)?.good===b.pools.find(x=>x.team===+n)?.good,'Этот отряд теперь заказывает другую оснастку.')
  if(op==='counter'||op==='reference')requireThat(a.bid?.id===b.bid?.id,'У соседей другой кандидат.')
  if(op==='signal'&&+k>=4)requireThat(team(a,+n).active?.find===team(b,+n).active?.find,'На этот раз в донесении другая находка.')
}
export function retell(run:Run,p:Pivot,alternative:string):Retelling{
  const {at,index,implicit}=p
  const t=at.t
  requireThat(t<run.turns.length&&p.choices.includes(alternative),'Такого выбора в этой декаде нет.')
  const rows:Parallel[]=[]
  let before=at,after=at
  for(let turn=t;turn<run.turns.length;turn++){
    const cmds=run.turns[turn]
    let lastCommand=''
    try{
      const first=turn===t?index:0
      if(turn===t){
        lastCommand=alternative
        if(alternative)after=act(after,alternative)
        if(!implicit)before=act(before,cmds[index])
      }
      for(const cmd of cmds.slice(first+Number(turn===t&&!implicit))){
        lastCommand=cmd
        checkTarget(before,after,cmd)
        after=act(after,cmd)
        before=act(before,cmd)
      }
      lastCommand=''
      before=finish(before)
      after=finish(after)
      rows.push({t:turn,original:before,altered:after})
      if(after.end)break
    }catch(error){
      return {rows,stop:{t:turn,command:lastCommand,before,why:(error as Error).message}}
    }
  }
  return {rows}
}
export function retryAt(run:Run,t:number){
  requireThat(play(run,false).end,'Новая попытка откроется после завершения осени.')
  const r=through(run,t)
  if(run.story!==undefined)r.story=run.story
  return r
}
