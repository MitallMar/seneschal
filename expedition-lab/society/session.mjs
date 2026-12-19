import {society,run} from './society.mjs'
import {cap,docked,places} from './common.mjs'

// A save is a recipe, not a second store of people, events or cargo.
function apply(w,cmd) {
  const a=w.groups[cmd.team]
  if(!a||w.t!==cmd.t||!Number.isInteger(cmd.team)||a.phase==='closed')throw Error('Stale order')
  if(cmd.kind==='back'){
    if(a.phase!=='site')throw Error('Not at work')
    a.order='back'
  }else if(cmd.kind==='prefer'){
    if(!docked(a)||!Number.isInteger(cmd.i)||!cap(w,a).known[cmd.i])throw Error('Unknown destination')
    a.order=cmd.i
  }else throw Error('Unsupported order')
}
export class History {
  constructor(seed,options){
    this.w=society(seed,options)
    this.commands=[]
    this.previewing=null
  }
  advance(h,near=-1,until=null){
    if(this.previewing)throw Error('Pending preview')
    return run(this.w,h,near,until)
  }
  preview(team,kind,i=null){
    const w=structuredClone(this.w)
    const cmd={team,kind,i,t:w.t}
    apply(w,cmd)
    const a=w.groups[team]
    run(w,a.at-w.t,a.i)
    this.previewing={cmd,w}
    return w
  }
  cancel(){this.previewing=null}
  commit(){
    if(!this.previewing||this.previewing.cmd.t!==this.w.t)throw Error('Missing order')
    this.commands.push(this.previewing.cmd)
    this.w=this.previewing.w
    this.cancel()
  }
  rewind(t){
    if(!Number.isInteger(t)||t<0||t>this.w.t)throw Error('Invalid time')
    const {w,commands}=History.open(JSON.stringify({version:this.w.version,
      seed:this.w.seed,c:this.w.c,t,commands:this.commands.filter(x=>x.t<t)}))
    this.cancel();this.w=w;this.commands=commands
  }
  save(){
    const {version,seed,c,t}=this.w
    return JSON.stringify({version,seed,c,t,commands:this.commands})
  }
  static open(raw){
    const {version,seed,c,t,commands}=JSON.parse(raw)
    const h=new History(seed,c)
    if(version!==h.w.version||!Number.isSafeInteger(t)||t<0||!Array.isArray(commands))throw Error('Invalid history')
    for(const cmd of commands){
      if(cmd.t>=t)throw Error('Order outside history')
      run(h.w,cmd.t-h.w.t)
      apply(h.w,cmd)
      h.commands.push(cmd)
    }
    run(h.w,t-h.w.t)
    return h
  }
}
