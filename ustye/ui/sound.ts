import { ui, s, top, notify, fetchOption, storeOption } from './state'
import { Ensemble, tracks, initial, type Track, type Room } from './score'
import { B, I, modal, note } from './common'

const titles:Record<Room,string>={ford:'Брод у дома',snow:'Первый снег',hall:'Гильдейская книга',smith:'У горна',stone:'Под сводом',lake:'Вода в глубине',hearth:'Тепло очага'}
const label:Record<Track,string>={tune:'Музыка',world:'Окружение',click:'Действия'}
const mix={...initial}
for(const k of tracks){
  const value=fetchOption('audio.'+k),n=Number(value)
  if(value!==''&&Number.isInteger(n)&&n>=0&&n<=100)mix[k]=n
}
let audio:AudioContext|undefined
let band:Ensemble|undefined
let music=0,ambience=0,index=0,event=0
let playing:Room|undefined
function setting():Room{
  if(ui.page!=='game')return 'ford'
  const context=ui.modals.filter(x=>!['menu','sounds','slots','guide'].includes(x)).at(-1)||''
  const [dialog,param]=context.split('.')
  if(['erla','dvor','intro','house','ending'].includes(dialog)||context==='site.inn')return 'hearth'
  if(context==='site.forge')return 'smith'
  const underground=ui.screen==='maze'||['tale','view','path','layers','odds'].includes(dialog)
  if(underground){
    const id=dialog==='tale'?s.tales[+param]?.route:['path','view','layers'].includes(dialog)?Number(param):ui.route
    return [2,6,7].includes(id)?'lake':'stone'
  }
  if(context==='land'||ui.screen==='town')return s.t>=6?'snow':'ford'
  return 'hall'
}
const active=()=>!document.hidden&&ui.audio
function play(){
  if(!active()||!audio||!band)return
  const seconds=band.phrase(setting(),audio.currentTime+.018,index++)
  music=window.setTimeout(play,seconds*1000)
}
function movement(){
  if(!active()||!audio||!band)return
  const seconds=band.surroundings(setting(),audio.currentTime+.012,event++)
  ambience=window.setTimeout(movement,seconds*1000)
}
export function scene(){
  if(!active()||!audio||!band)return
  const room=setting()
  if(room===playing)return
  playing=room
  band.scene(room,audio.currentTime)
  window.clearTimeout(ambience)
  ambience=window.setTimeout(movement,480)
}
function stop(){
  window.clearTimeout(music);window.clearTimeout(ambience)
  const old=audio
  if(!old)return
  band?.fade()
  playing=undefined;audio=undefined;band=undefined
  window.setTimeout(()=>{if(old.state!=='closed')void old.close().catch(()=>{})},140)
}
export function audioToggle(){
  if(ui.audio){ui.audio=false;stop();return}
  const engine=new AudioContext()
  audio=engine
  try{
    band=new Ensemble(engine,mix)
    ui.audio=true
    void engine.resume().catch(()=>{
      if(engine===audio){
        ui.audio=false;stop()
        notify('Браузер заблокировал звук. Нажмите на динамик ещё раз.',true)
      }
    })
    scene();play()
  }catch{
    ui.audio=false;stop()
    throw Error('Браузер не смог открыть звук.')
  }
}
export function cue(op:string){
  if(active()&&band&&audio)band.cue(op,s.end,audio.currentTime+.007)
}
function level(track:Track,n:number){
  mix[track]=n
  band?.level(track,n)
  storeOption('audio.'+track,String(n))
}
export function setLevel(target:HTMLInputElement){
  const track=target.dataset.track as Track
  if(top()!=='sounds'||!tracks.includes(track))return
  const n=target.valueAsNumber
  if(!Number.isInteger(n)||n<0||n>100)return
  level(track,n)
  const out=target.parentElement?.querySelector('output')
  if(out)out.textContent=n+'%'
}
export function defaults(){
  for(const k of tracks)level(k,initial[k])
}
export function soundPanel(){
  return modal('За окном · '+titles[setting()],'Музыка и звуки',
    B('audio',I(ui.audio?'audio':'mute',22)+(ui.audio?' Выключить звук':' Включить звук'),'btn '+(ui.audio?'teal':'primary')+' full')+
    '<div class="mixer">'+tracks.map(k=>`<label><b>${label[k]}</b><input type="range" min="0" max="100" step="1" value="${mix[k]}" data-track="${k}" aria-label="${label[k]}"><output>${mix[k]}%</output></label>`).join('')+'</div>'+
    note('В доме трещат поленья, в кузне слышен молот, у Белой двери звенит вода. Громкость запоминается. При запуске страницы звук всегда выключен.'),
    B('levels','Вернуть уровни','link')+B('close','Назад','btn soft'))
}
document.addEventListener('visibilitychange',()=>{
  if(!audio||!ui.audio)return
  window.clearTimeout(music);window.clearTimeout(ambience)
  if(document.hidden)void audio.suspend().catch(()=>{})
  else{
    const engine=audio
    void engine.resume().then(()=>{
      if(engine!==audio||!active())return
      playing=undefined
      scene()
      music=window.setTimeout(play,4800)
    }).catch(()=>{})
  }
})
