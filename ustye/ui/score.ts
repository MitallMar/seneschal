// Original, self-contained score. Audio times are in seconds. A voice has
// a finite lifetime, including room tails. Rendering also works offline for QA.
export const tracks=['tune','world','click'] as const
export type Track=typeof tracks[number]
export type Mix=Record<Track,number>
export const rooms=['ford','snow','hall','smith','stone','lake','hearth'] as const
export type Room=typeof rooms[number]
export const initial:Mix={tune:60,world:44,click:48}
const midi=(k:number)=>440*Math.pow(2,(k-69)/12)
const pluck=[[1,1],[2.001,.33],[3.007,.14],[4.01,.04],[5.03,.024]]
const bowed=[[1,1],[1.003,.17],[2.003,.08],[3,.048]]
const bell=[[1,1],[2.72,.35],[4.11,.095],[5.47,.05]]
const pulse=[[1,1],[1.5,.48],[3.1,.19]]
const keys=[38,34,36,41,43,38,33,38]
const underground=[38,41,38,34,36,33,38,38]
const melody=[
  [62,69,65,64,62],[65,62,60,58],[60,64,67,65,62],[65,69,72,69],
  [70,69,67,65,62],[62,57,65,64],[64,62,60,57,55],[57,62,65,64,62],
  [62,65,69,72,69],[70,65,62,60],[60,64,67,69,67],[65,64,60,57],
  [55,62,67,70,69],[65,64,62,57],[57,60,64,65,64],[62,57,53,50]
]
const acoustics:Record<Room,[number,number,number,number]>={
  // Lowest layer, its level, the second layer, and its level.
  ford:[340,.17,2100,.038],snow:[170,.18,975,.035],hall:[230,.12,1180,.018],
  smith:[147,.13,860,.05],stone:[118,.13,610,.026],lake:[160,.17,1600,.027],hearth:[240,.11,1150,.043]
}
export class Ensemble {
  private ctx:BaseAudioContext
  private lanes:Record<Track,GainNode>
  private buffer:AudioBuffer
  private master:GainNode
  private echoes:DelayNode
  private noise:AudioBufferSourceNode[]=[]
  private bed?:GainNode
  private active?:Room
  constructor(ctx:BaseAudioContext,mix:Mix){
    this.ctx=ctx
    const master=ctx.createGain(),wall=ctx.createDynamicsCompressor()
    master.gain.value=.61
    wall.threshold.value=-14;wall.ratio.value=5;wall.knee.value=6
    wall.attack.value=.003;wall.release.value=.15
    master.connect(wall);wall.connect(ctx.destination)
    this.master=master
    this.lanes={tune:ctx.createGain(),world:ctx.createGain(),click:ctx.createGain()}
    for(const k of tracks){
      this.lanes[k].gain.value=mix[k]/100
      this.lanes[k].connect(master)
    }
    const delay=ctx.createDelay(.8),cut=ctx.createBiquadFilter(),dry=ctx.createGain()
    delay.delayTime.value=.293
    cut.type='lowpass';cut.frequency.value=1700
    dry.gain.value=.21
    delay.connect(cut);cut.connect(dry);dry.connect(master);dry.connect(delay)
    this.echoes=delay
    this.lanes.tune.connect(delay)
    this.buffer=ctx.createBuffer(1,Math.floor(ctx.sampleRate*3.1),ctx.sampleRate)
    let seed=127
    const samples=this.buffer.getChannelData(0)
    for(let i=0;i<samples.length;i++){
      seed=(Math.imul(1664525,seed)+1013904223)>>>0
      samples[i]=seed/2147483648-1
    }
  }
  level(k:Track,n:number){
    this.lanes[k].gain.setTargetAtTime(Math.min(1,Math.max(0,n/100)),this.ctx.currentTime,.018)
  }
  private env(to:AudioNode,at:number,duration:number,peak:number,attack:number,pan:number){
    const c=this.ctx
    const gain=c.createGain(),space=c.createStereoPanner()
    space.pan.value=pan
    gain.connect(space);space.connect(to)
    gain.gain.setValueAtTime(.000001,at)
    gain.gain.linearRampToValueAtTime(peak,at+attack)
    if(duration>1.65)gain.gain.exponentialRampToValueAtTime(peak*.26,at+duration*.29)
    gain.gain.exponentialRampToValueAtTime(.00001,at+duration)
    gain.gain.linearRampToValueAtTime(0,at+duration+.01)
    return gain
  }
  private voice(track:Track,hz:number,t:number,duration:number,strength:number,pan:number,parts=pluck,rise=.01,sweep=1){
    const env=this.env(this.lanes[track],t,duration,strength,rise,pan)
    for(const [ratio,amp] of parts){
      if(hz*ratio>this.ctx.sampleRate*.46)continue
      const node=this.ctx.createOscillator(),level=this.ctx.createGain()
      node.type='sine'
      node.frequency.setValueAtTime(hz*ratio,t)
      if(sweep!==1)node.frequency.exponentialRampToValueAtTime(hz*ratio*sweep,t+Math.min(.2,duration))
      level.gain.value=amp
      node.connect(level);level.connect(env)
      node.start(t);node.stop(t+duration+.02)
      node.onended=()=>{node.disconnect();level.disconnect()}
    }
  }
  private hush(track:Track|GainNode,hz:number,t:number,hold:number,amount:number,pan:number,q=.85){
    const from=this.ctx.createBufferSource(),filter=this.ctx.createBiquadFilter()
    from.buffer=this.buffer;from.loop=true
    filter.type='bandpass'
    filter.frequency.value=hz;filter.Q.value=q
    from.connect(filter)
    if(typeof track==='string')filter.connect(this.env(this.lanes[track],t,hold,amount,.006,pan))
    else{
      const g=this.ctx.createGain(),stereo=this.ctx.createStereoPanner()
      g.gain.value=amount
      stereo.pan.value=pan
      filter.frequency.linearRampToValueAtTime(hz*1.14,t+2)
      filter.frequency.linearRampToValueAtTime(hz*.9,t+8)
      filter.connect(g);g.connect(stereo);stereo.connect(track)
      this.noise.push(from)
    }
    from.start(t,Math.abs((pan*7.7+t*.13)%2.9))
    if(hold)from.stop(t+hold+.05)
    from.onended=()=>{from.disconnect();filter.disconnect()}
  }
  scene(place:Room,t:number){
    if(place===this.active)return
    if(this.bed){
      this.bed.gain.cancelScheduledValues(t)
      this.bed.gain.setTargetAtTime(0,t,.2)
      this.noise.forEach(src=>src.stop(t+1.35))
      this.noise=[]
    }
    const bed=this.ctx.createGain()
    bed.gain.setValueAtTime(0,t)
    bed.gain.setTargetAtTime(.32,t,.6)
    bed.connect(this.lanes.world)
    this.bed=bed;this.active=place
    const [a,b,c,d]=acoustics[place]
    this.hush(bed,a,t,0,b,-.31)
    this.hush(bed,c,t,0,d,.42)
  }
  phrase(place:Room,t:number,index:number){
    const far=place==='stone'||place==='lake',frost=place==='snow'
    const step=index%8,root=(far?underground:keys)[step]
    const notes=melody[index%16]
    const length=far?1.18:frost?.95:.82
    const sound=(key:number,delay:number,hold:number,value:number,pan:number,soft=false)=>
      this.voice('tune',midi(key),t+delay,hold,value,pan,soft?bowed:pluck,soft?.51:.012)
    sound(root,0,6.45,.055,-.07,true)
    sound(root+7,.4,4.8,.026,.29,true)
    notes.forEach((v,i)=>{
      if(far&&i%2)return
      const at=i*length+(i===2?.22:0)+(i%2?.014:0)
      sound(v,at,2.25,i===0?.054:.041,-.28+.07*i)
      if(!far&&i===1)sound(root+12,at+.18,2.65,.026,.32)
      if(i===2&&index%3===2)sound(v+12,at+.64,1.9,.012,.39)
    })
    if(frost&&index%2)this.voice('tune',midi(root+36),t+.24,3.8,.023,.47,bell,.06)
    return (far?7.7:frost?6.6:5.7)+(index%4===3?3.4:0)
  }
  surroundings(place:Room,t:number,n:number){
    const side=n%2?.34:-.44
    if(place==='smith'){
      for(const dt of [0,.49]){
        this.voice('world',598+6*(n%3),t+dt,1.27,.049,side,bell,.004)
        this.hush('world',3991,t+dt,.32,.13,side)
      }
    }else if(place==='stone'||place==='lake'){
      const hz=place==='lake'?812:612
      this.voice('world',hz,t,.38,.042,side,[[1,1]],.009,1.22)
      this.voice('world',hz,t+.21,1,.014,-side,[[1,1]],.016,1.18)
      this.hush('world',1900,t,.24,.055,side)
    }else if(place==='ford'&&n%3===0){
      this.voice('world',1760,t,.28,.012,side,[[1,1]],.045,1.22)
      this.voice('world',1460,t+.21,.34,.011,side,[[1,1]],.035,.85)
    }else if(place==='hearth'||place==='hall'){
      this.hush('world',1960,t,.135,.085,side)
      this.hush('world',2310,t+.37,.094,.069,side)
    }else this.hush('world',264,t,2.23,.093,side)
    return [3.91,5.12,3.37,5.58,4.72][n%5]
  }
  cue(action:string,end:string,t:number){
    const epilogue=action==='seal'&&end
    if(action==='seal'){
      this.hush('click',715,t,.19,.195,-.07)
      this.voice('click',177,t,.29,.127,0,pulse,.003,.43)
    }
    if(['open','close','dismiss','go','team'].includes(action))this.hush('click',2960,t,.15,.085,.12)
    const tones=epilogue?end==='won'?[50,57,62,65,69,74]:[57,53,52,50]:
      action==='seal'?[50,57,65,62]:action==='do'||action==='assign'?[57,62]:action==='why'?[43,42]:
      action==='audio'?[62,69]:action==='route'?[67]:[62]
    tones.forEach((n,i)=>this.voice('click',midi(n),t+i*(epilogue?.22:.083),
      epilogue?2.8:.47,tones.length===1?.021:.055,-.09+i*.06))
  }
  fade(){
    const t=this.ctx.currentTime
    this.master.gain.setTargetAtTime(0,t,.022)
    this.echoes.disconnect()
  }
}
