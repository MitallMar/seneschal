// An optional original, quiet bourdon and plucked motif. No samples or network.
import { ui, s } from './state'
let audio:AudioContext|undefined
let bus:GainNode
let pulse=0
let tick=0
const midi=(key:number)=>440*Math.pow(2,(key-69)/12)
function note(key:number,delay=0,hold=.5,strength=.10,soft=false){
  if(!audio||!ui.audio||document.hidden)return
  const t=audio.currentTime+delay
  const gain=audio.createGain()
  gain.connect(bus)
  const attack=soft?.45:.013
  gain.gain.setValueAtTime(.00001,t)
  gain.gain.exponentialRampToValueAtTime(strength,t+attack)
  gain.gain.exponentialRampToValueAtTime(.00001,t+hold)
  for(const [multiple,amplitude] of [[1,1],[2,soft?.06:.33],[3,soft?.04:.15],[4.01,soft?0:.03]]){
    if(!amplitude)continue
    const node=audio.createOscillator(),level=audio.createGain()
    node.type='sine'
    node.frequency.value=midi(key)*multiple
    level.gain.value=amplitude
    node.connect(level);level.connect(gain)
    node.start(t);node.stop(t+hold+.05)
    node.onended=()=>{node.disconnect();level.disconnect()}
  }
}
function music(){
  if(!audio||!ui.audio||document.hidden)return
  const dark=ui.screen==='maze'&&ui.page==='game'
  const root=(dark?[38,41,38,34,36,33,38,38]:[38,34,36,41,43,38,33,38])[tick%8]
  const tune=[
    [62,69,65,64,62],[65,62,60,58],[60,64,67,65,62],[65,69,72,69],
    [70,69,67,65,62],[62,57,65,64],[64,62,60,57,55],[57,62,65,64,62]
  ][tick%8]
  note(root,0,6,.067,true)
  note(root+7,.4,4,.028,true)
  const length=dark?1.18:.82
  tune.forEach((v,i)=>{
    const at=i*length+(i===2?.22:0)
    if(dark&&i%2)return
    note(v,at,2.4,.051)
    note(v,at+.24,1.5,.008)
    if(!dark&&i===1)note(root+12,at+.12,2.3,.032)
  })
  tick++
  pulse=window.setTimeout(music,(dark?7700:5700)+(tick%4?0:3400))
}
export function audioToggle(){
  if(!audio){
    audio=new AudioContext()
    bus=audio.createGain()
    bus.connect(audio.destination)
    bus.gain.value=.45
  }
  ui.audio=!ui.audio
  if(ui.audio){
    audio.resume().catch(()=>{ui.audio=false})
    music()
  }else{
    window.clearTimeout(pulse)
    void audio.suspend()
  }
}
export function cue(op:string){
  if(!ui.audio)return
  const end=op==='seal'&&s.end
  const tones=end?s.end==='won'?[50,57,62,65,69,74]:[57,53,52,50]:
    op==='seal'?[50,57,65,62]:op==='open'?[65,69]:op==='do'||op==='assign'?[57,62]:op==='why'?[43,42]:[62]
  tones.forEach((n,i)=>note(n,i*(end?.19:.075),end?2.8:.4,tones.length===1?.018:.043))
}
document.addEventListener('visibilitychange',()=>{
  if(!audio||!ui.audio)return
  window.clearTimeout(pulse)
  if(document.hidden)void audio.suspend()
  else{void audio.resume();music()}
})
