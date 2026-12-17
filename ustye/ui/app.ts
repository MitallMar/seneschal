import { inspectOrder, confirmOrder, orderSheet, toggleChecking } from './intent'
import { schoolRun } from '../sim/school'
import { lesson } from './lessons'
import { examRetry, handbook, leaveSchool, lessonPane, lightStep, observedStep, schoolAction, schoolBar } from './school'
import { defaultSignature, otherSignature } from '../sim/heritage'
import type { Start, Site, Order, Run } from '../sim/types'
import { defaults } from '../sim/new'
import { parseRun, labelSafe } from '../sim/game'
import { team } from '../sim/core'
import { longRoute } from '../sim/maze'
import { pending } from '../sim/stories'
import { ui, s, run, routes, selected, dialog, app, hint, pop, file, top, openDialog, swap,
  go, pickTeam, clear, rememberUI, createSeason, separateSlot, loadRun, getSlot, emptySlot, download, plan, undo, redo,
  nextTurn, notify, copySave, temporary, proposeSlot, canReplace, exportRaw, warnClose, type Screen, type Chapter, type Shelf } from './state'
import { B, aside, modal, note } from './common'
import { front, charter, guide, introduction, menu, overwrite, slotPane } from './front'
import { header, town, inbox, site, panorama, dvor } from './town'
import { maze, atlasHelp, place, odds, tale, makeOrders } from './route'
import { master, teamsPage, gate, invitations, hero, leaveCheck, peopleBook } from './people'
import { supplyPage } from './store'
import { bookPage, letter, moneyPage } from './book'
import { calendar, meetingsPanel, report, reset, review, ending } from './time'
import { personal, experience } from './master'
import { revisit, confirmRetry } from './revisit'
import { retryAt } from '../sim/revisit'
import { samples, briefing, freshBrief } from './shorts'
import { openStory } from '../sim/scenarios'
import { actionName } from './action'
import { city } from './city'
import type { Address } from '../sim/types'
import { layers } from './atlasbook'
import { river } from './river'
import { patrons, emblem } from './keepsake'
import { erla } from './erla'
import { outcome } from './result'
import { house, houses } from './homes'
import { cashbook, cashbooks } from './wallets'
import { sharedOrders } from './pool'
import { conversation, wordLedger } from './vows'
import { peoples, residentCard } from './lineage'
import { neighbors } from './locals'
import { finding } from './finds'
import { destinationPage } from './routes'
import { scaleSheet } from './receipts'
import { fitPerson, rosterChoice } from './fitting'
import { otherYard } from './rival'
import { landOffice } from './plot'
import { groupLesson } from './training'
import { fullView } from './below'
import { fitting, evaluation, changesPane } from './compare'
import { attachLife, mountPan } from './life'
import { cue, audioToggle, defaults as soundDefaults, scene, soundPanel, setLevel } from './sound'

type Assets={codec:string,art:Record<string,string>}
const assets=(window as unknown as {USTYE:Assets}).USTYE
for(const [id,value] of Object.entries(assets.art)){
  const source=atob(value),data=new Uint8Array(source.length)
  for(let i=0;i<source.length;i++)data[i]=source.charCodeAt(i)
  const url=URL.createObjectURL(new Blob([data],{type:'image/'+assets.codec}))
  document.documentElement.style.setProperty('--a-'+id,'url("'+url+'")')
}
if(!Object.keys(assets.art).length)document.documentElement.classList.add('plain')
assets.art={}
function overlay(key:string){
  const [name,id,arg]=key.split('.'),n=Number(id)
  switch(name){
  case 'intent':return orderSheet()
  case 'lesson':return lessonPane()
  case 'handbook':return handbook()
  case 'examRetry':return examRetry()
  case 'leaveSchool':return leaveSchool()
  case 'slots':return slotPane()
  case 'shorts':return samples()
  case 'brief':return briefing()
  case 'overwrite':return overwrite()
  case 'menu':return menu()
  case 'sounds':return soundPanel()
  case 'guide':return guide()
  case 'charter':return charter()
  case 'city':return city()
  case 'intro':return introduction()
  case 'idle':return modal('Автозапись недоступна','Скачать перед выходом?',
    note('В этом окне браузер не сохраняет игру. Скачайте партию для продолжения.'),
    B('forceTitle','Выйти','btn soft')+B('download','Скачать партию','btn primary'))
  case 'master':return master()
  case 'experience':return experience()
  case 'personal':return personal(id)
  case 'river':return river(n,Number(arg))
  case 'calendar':return calendar()
  case 'meetings':return meetingsPanel()
  case 'reset':return reset()
  case 'destinations':return destinationPage(n,arg as Order)
  case 'receipts':return scaleSheet()
  case 'review':return review()
  case 'report':return report(n)
  case 'past':return revisit(key.slice(5))
  case 'retryAt':return confirmRetry(n)
  case 'fit':return fitting(n,arg?Number(arg):-1)
  case 'changes':return changesPane()
  case 'ending':return ending()
  case 'site':return site(id as Site)
  case 'land':return panorama(n)
  case 'dvor':return dvor()
  case 'emblem':return emblem(n,Number(arg))
  case 'patrons':return patrons(id)
  case 'erla':return erla(n)
  case 'layers':return layers(n,Number(arg))
  case 'inbox':return inbox()
  case 'gate':return gate()
  case 'invite':return invitations()
  case 'finding':return finding(n)
  case 'roster':return fitPerson(key.slice(7))
  case 'rival':return otherYard()
  case 'plot':return landOffice()
  case 'method':return groupLesson(n)
  case 'neighbors':return neighbors()
  case 'houses':return houses(n)
  case 'house':return house(id as Address,Number(arg))
  case 'outcome':return outcome(n)
  case 'pocket':return cashbook(n)
  case 'wallets':return cashbooks()
  case 'pool':return sharedOrders(n,arg)
  case 'vow':return conversation(n)
  case 'words':return wordLedger()
  case 'peoples':return peoples()
  case 'from':return residentCard(n)
  case 'hero':return hero(n)
  case 'leave':return leaveCheck(n)
  case 'people':return peopleBook()
  case 'tale':return tale(n)
  case 'odds':return odds(id)
  case 'path':return place(n)
  case 'view':return fullView(n)
  case 'atlas':return atlasHelp()
  case 'letter':return letter(id)
  default:throw Error('Неизвестная страница '+name)
  }
}
function page(){
  if(ui.page!=='game')return front()
  const main={town,teams:teamsPage,maze,store:supplyPage,money:moneyPage,book:bookPage}[ui.screen]()
  return `<div class="dock">${header()}${schoolBar()}</div><main class="shell content page-${ui.screen}">${ui.relocated?aside('В другой вкладке изменилась ячейка '+ui.relocated+'. Оба варианта оставлены. Теперь вы в ячейке '+ui.slot+'. '+B('relocated','Понятно','link'),'teal','book'):''}${temporary(ui.slot)?aside('Автозапись недоступна. Перед закрытием скачайте партию. '+B('download','Скачать','link'),'warn'):''}${main}</main>`
}
let lastPage='',lastDialog='',lastView=''
const savedPosition=new Map<string,number>()
function rememberOpen(where:Element){
  return Array.from(where.querySelectorAll('details')).map(x=>x.open)
}
function restoreOpen(where:Element,open:boolean[]){
  const details=where.querySelectorAll('details')
  if(details.length===open.length)details.forEach((v,i)=>{v.open=open[i]})
}
function render(){
  const view=ui.page+(ui.page==='game'?[ui.screen,ui.screen==='book'?ui.chapter:'',ui.screen==='store'?ui.shelf:''].join('-'):'')
  const same=view===lastView
  const y=window.scrollY
  const pane=dialog.querySelector('.pane-body')
  if(lastDialog&&pane)savedPosition.set(lastDialog,pane.scrollTop)
  const k=top()
  const main=page(),windowHtml=k?overlay(k):''
  if(hint.parentElement===dialog)document.body.appendChild(hint)
  if(pop.parentElement===dialog)document.body.appendChild(pop)
  pop.hidden=true
  if(!k&&dialog.open)dialog.close()
  document.body.className=(ui.page==='game'?'playing':'cover')+(ui.compact?' compact-ui':'')+(k?' dialog-visible':'')+(s.end?' finished':'')
  if(main!==lastPage){
    const remembered=rememberOpen(app)
    app.innerHTML=main
    if(same)restoreOpen(app,remembered)
    lastPage=main
  }
  if(k){
    const remembered=rememberOpen(dialog)
    dialog.innerHTML=windowHtml
    if(lastDialog===k)restoreOpen(dialog,remembered)
    if(!dialog.open)dialog.showModal()
    dialog.querySelector<HTMLElement>('.pane-body')!.scrollTop=savedPosition.get(k)||0
    dialog.append(pop,hint)
  }else if(lastDialog){
    dialog.replaceChildren()
    savedPosition.clear()
  }
  scene()
  attachLife()
  mountPan()
  lastView=view;lastDialog=k
  window.scrollTo(0,same?y:0)
  lightStep()
}
let message=''
function completeStart(r:Run|null,id:number,resume=false){
  clear()
  if(r){loadRun(r,id,resume);if(freshBrief())openDialog('brief');else if(lesson()&&!r.school?.folded)schoolAction('teach','open')}
  else{
    createSeason(id)
    if(ui.welcome){ui.welcome=false;rememberUI();openDialog('intro')}
  }
  if(!ui.storage)message='Запись в браузере заблокирована. В меню можно скачать партию.'
}
function writeNew(){
  const slot=emptySlot()
  if(slot)completeStart(ui.pendingImport,slot)
  else openDialog('slots')
}
function goTo(dest:string){
  if(['letters','contracts','history','repute'].includes(dest)){
    if(dest==='history'){ui.history=-1;ui.filter='all'}
    ui.chapter=dest as Chapter
    go('book')
  }else if(['stock','sites'].includes(dest)){
    ui.shelf=dest==='stock'?'goods':'sites'
    go('store')
  }else{
    if(dest==='book'&&pending(s).length&&ui.screen!=='book')ui.chapter='letters'
    go(dest as Screen)
  }
}
function openTeam(id:number){
  const g=team(s,id)
  if(!g||g.gone){openDialog('people');return}
  pickTeam(id)
  go('teams')
}
function mutate(cmd:string){
  const [op,a]=cmd.split('.')
  const prior=s
  plan([cmd])
  message=actionName(prior,cmd)
  if(op==='reply'){
    ui.modals.pop()
    if(a==='bert'&&selected()?.type==='free')pickTeam()
    const l=s.replies.at(-1)!
    message='Решение записано · '+l.line
  }else if(op==='form'){
    ui.reserve=[]
    openTeam(s.teams.length-1)
  }else if(op==='hire'){
    if(top().startsWith('hero.'))ui.modals.pop()
    openDialog('gate')
    if(ui.reserve.length<8&&!ui.reserve.includes(+a))ui.reserve.push(+a)
    message+=' · отметка для новой связки'
  }else if(op==='fire'){
    ui.modals=ui.modals.filter(x=>!x.startsWith('leave.')&&!x.startsWith('hero.'))
  }else if(['order','sign'].includes(op))pickTeam(+a)
  else if((op==='move'||op==='reference')&&!selected())pickTeam()
  const xp=s.master.level-prior.master.level
  if(xp>0)message+=' · уровень старшины '+s.master.level
}
function assign(){
  const g=selected()
  if(!g)throw Error('Не выбран отряд.')
  const commands=makeOrders(g)
  if(!commands.length)return
  plan(commands)
  pickTeam()
  const x=routes.find(a=>a.g.id===g.id)
  message=(g.type==='free'?'Уговор принят · ':'Распоряжение · ')+g.name+(x?.view.stop?' · '+x.view.stop:'')
}
function randomSeed(){
  const index=(n:number)=>crypto.getRandomValues(new Uint32Array(1))[0]%n
  ui.setup.seed=['Жёлтая','Медная','Сырая','Тихая','Мокрая','Ветреная','Тёмная','Серая'][index(8)]+' '+
    ['протока','гавань','межа','заря','осень','тропа','гора','рябь'][index(8)]+' '+(index(990)+10)
}
function syncField(){
  if(ui.page!=='setup')return
  const name=document.querySelector<HTMLInputElement>('#name')
  const seed=document.querySelector<HTMLInputElement>('#seed')
  if(name)ui.setup.name=labelSafe(name.value)
  if(seed)ui.setup.seed=labelSafe(seed.value)
}
function doAction(key:string){
  const [op,v]=key.split(':'),n=Number(v)
  const close=()=>ui.modals.pop()
  switch(op){
  case 'why':throw Error(key.slice(4))
  case 'title':
    if(temporary(ui.slot)&&ui.page==='game'){openDialog('idle');break}
    clear();ui.page='title';ui.pendingImport=null;ui.startOver=false;break
  case 'forceTitle':clear();ui.page='title';break
  case 'setup':
    ui.setup={...(ui.page==='game'?s.start:defaults)}
    clear();ui.page='setup';break
  case 'portrait':
    ui.setup.portrait=n
    if([defaultSignature(8),defaultSignature(9),''].includes(ui.setup.name))ui.setup.name=defaultSignature(n)
    break
  case 'mode':ui.setup.mode=v as Start['mode'];break
  case 'origin':ui.setup.origin=v as Start['origin'];break
  case 'random':randomSeed();break
  case 'rename':ui.setup.name=otherSignature(ui.setup,crypto.getRandomValues(new Uint32Array(1))[0]);break
  case 'past':swap('past.'+v);break
  case 'forkFile':download(retryAt(run,n));message='Начало декады передано браузеру.';break
  case 'fork':{
    const old=ui.slot,id=separateSlot(retryAt(run,n))
    message='Новая попытка · '+id+'. Итог сохранён в ячейке '+old+'.'
    break
  }
  case 'retry':
    ui.setup={...s.start};ui.startOver=true;ui.pendingImport=null;writeNew();break
  case 'school':ui.pendingImport=schoolRun();ui.startOver=false;writeNew();break
  case 'answer':case 'teach':schoolAction(op,v);break
  case 'explain':toggleChecking();break
  case 'short':ui.pendingImport=openStory(n);ui.startOver=false;writeNew();break
  case 'new':
    if(!ui.setup.name||!ui.setup.seed)throw Error('Впишите имя старшины и название осени.')
    ui.startOver=true;ui.pendingImport=null;writeNew();break
  case 'resume':{
    const r=getSlot(n)
    if(!r)throw Error('Не удалось прочитать запись.')
    completeStart(r,n,true)
    break
  }
  case 'download':{
    const r=n?getSlot(n):run
    if(!r)throw Error('Партия недоступна.')
    download(r)
    message='Файл сохранения передан браузеру.'
    break
  }
  case 'import':file.value='';file.click();return false
  case 'relocated':ui.relocated=0;break
  case 'raw':exportRaw(n);break
  case 'copy':{
    const prev=ui.slot
    copySave(n)
    message='Копия в ячейке '+n+'. Игра продолжается в ячейке '+prev+'.'+(temporary(n)?' Копия доступна в этой вкладке.':'')
    break
  }
  case 'choose':
    if(getSlot(n)==null)completeStart(ui.pendingImport,n)
    else{proposeSlot(n);openDialog('overwrite')}
    break
  case 'cancel-new':
    ui.pendingImport=null;ui.startOver=false;ui.chooseSlot=0;close();break
  case 'replace':
    if(v)swap(v)
    else if(!canReplace()){
      close();message='Пока окно было открыто, запись изменилась. Выберите ячейку ещё раз.'
    }else completeStart(ui.pendingImport,ui.chooseSlot)
    break
  case 'levels':soundDefaults();break
  case 'audio':audioToggle();message=ui.audio?'Звук включён':'Звук выключен';break
  case 'full':
    if(document.fullscreenElement)void document.exitFullscreen()
    else if(document.documentElement.requestFullscreen)void document.documentElement.requestFullscreen().catch(()=>notify('Браузер заблокировал полноэкранный режим.',true))
    else notify('Полноэкранный режим не поддерживается.',true)
    return false
  case 'compact':ui.compact=!ui.compact;rememberUI();break
  case 'close':
    if(top()==='slots'){ui.pendingImport=null;ui.startOver=false}
    close();break
  case 'dismiss':ui.pendingImport=null;ui.startOver=false;clear();break
  case 'open':openDialog(v);break
  case 'go':goTo(v);break
  case 'team':openTeam(n);break
  case 'pick':pickTeam(n);break
  case 'plan':
    if(ui.selected!==n)pickTeam(n)
    go('maze');break
  case 'tags':ui.tags=!ui.tags;break
  case 'motion':ui.motion=!ui.motion;rememberUI();break
  case 'shelf':ui.shelf=v as Shelf;break
  case 'stock':
    if(ui.selected!==n)pickTeam(n)
    goTo('stock');break
  case 'inspect':
    pickTeam(ui.selected,n)
    go('maze');break
  case 'route':{
    const g=selected()
    if(!g||g.active||g.missing||g.agency){openDialog('path.'+n);break}
    if(ui.route!==n){ui.via=g.route===n?g.via:-1;ui.spare=g.route===n?g.backup:false}
    ui.route=n
    if(!longRoute(n))ui.spare=false
    if(['train','rest'].includes(ui.mode))ui.mode='work'
    break
  }
  case 'consider':{
    const [who,spot,style]=v.split('.')
    pickTeam(+who,+spot)
    ui.mode=style as Order
    if(s.teams[+who].route!==+spot)ui.spare=false
    go('maze')
    break
  }
  case 'revert-route':pickTeam();break
  case 'order':ui.mode=v as Order;break
  case 'via':ui.via=n;break
  case 'spare':ui.spare=!ui.spare;break
  case 'assign':assign();break
  case 'roster':{
    const pick=rosterChoice(v)
    if(!pick||pick.reason)throw Error(pick?.reason||'Нет свободного места.')
    plan(pick.commands)
    message='Изменён состав · '+pick.g.name
    openTeam(pick.g.id)
    break
  }
  case 'art':swap('personal.'+v);break
  case 'change':swap('fit.'+v);break
  case 'fit':{
    const [id,drop,index]=v.split('.').map(Number)
    const result=evaluation(id,drop)
    const x=result.list[index]
    if(!x)throw Error('Это предложение уже недоступно.')
    plan(x.commands)
    message=x.title+' · '+(x.view.stop?'старший пока против':'успех '+x.view.clear+'%')
    close()
    break
  }
  case 'reserve':
    if(ui.reserve.includes(n))ui.reserve=ui.reserve.filter(x=>x!==n)
    else if(ui.reserve.length<8)ui.reserve.push(n)
    else throw Error('В отряд войдут не больше восьми.')
    break
  case 'form':mutate('form.'+ui.reserve.join('.'));break
  case 'do':mutate(v);break
  case 'day':ui.history=n;break
  case 'filter':ui.filter=v;break
  case 'redo':
    redo();message='Распоряжение возвращено.'
    if(top()!=='meetings')clear()
    break
  case 'undo':case 'reset':
    undo(op==='reset')
    if(op==='reset'||!['meetings','master'].includes(top()))clear()
    message=op==='reset'?'Все распоряжения декады сняты.':'Последнее распоряжение отменено.'
    break
  case 'review':openDialog(s.end?'ending':'review');break
  case 'seal':
    if(top()!=='review')return false
    nextTurn()
    clear();go('town');openDialog('report.'+(s.t-1));break
  default:throw Error('Неизвестное действие · '+op)
  }
  return true
}
function dispatch(key:string){
  try{
    message=''
    hint.className=''
    syncField()
    const step=lesson()
    if(key==='commitOrder')key=confirmOrder()
    else if(inspectOrder(key,key==='sampleLoan')){
      if(step?.id==='advance'&&step.target===key)observedStep(step,key)
      render()
      return
    }
    if(doAction(key)){
      observedStep(step,key)
      render()
    }
    if(message)notify(message)
    cue(key.split(':')[0])
  }catch(err){
    notify(err instanceof Error?err.message:'Действие недоступно.',true)
    cue('why')
  }
}
window.addEventListener('beforeunload',event=>{
  if(warnClose()){
    event.preventDefault()
    event.returnValue=true
  }
})
let justClicked=false
document.addEventListener('click',e=>{
  const target=e.target as HTMLElement|null,button=target?.closest<HTMLElement>('[data-a]')
  if(button?.dataset.a){
    e.preventDefault()
    if(justClicked&&button.dataset.a==='seal')return
    const a=button.dataset.a
    if(a==='review'){
      justClicked=true
      window.setTimeout(()=>{justClicked=false},270)
    }
    const focused=e.detail===0
    dispatch(a)
    if(focused){
      const root=dialog.open?dialog:app
      const next=[...root.querySelectorAll<HTMLElement>('[data-a]')].find(x=>x.dataset.a===a)
      if(next)next.focus({preventScroll:true})
    }
  }else if(target===dialog){
    const r=dialog.getBoundingClientRect()
    if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dispatch('close')
  }
})
dialog.addEventListener('input',e=>{
  if(e.target instanceof HTMLInputElement&&e.target.type==='range')setLevel(e.target)
})
dialog.addEventListener('change',e=>{
  if(!(e.target instanceof HTMLSelectElement)||!top().startsWith('past.'))return
  const story=e.target.dataset.story
  if(!story)return
  const pick=(key:string)=>Number(dialog.querySelector<HTMLSelectElement>('select[data-story="'+key+'"]')?.value)
  dispatch('past:'+pick('day')+(story==='day'?'':'.'+pick('order')+(story==='order'?'':'.'+pick('choice'))))
  dialog.querySelector<HTMLSelectElement>('select[data-story="'+story+'"]')?.focus({preventScroll:true})
})
dialog.addEventListener('cancel',e=>{e.preventDefault();dispatch('close')})
document.addEventListener('keydown',e=>{
  if(e.ctrlKey||e.altKey||e.metaKey||e.repeat)return
  const tag=(e.target as HTMLElement)?.tagName
  if(e.code==='Escape'&&!dialog.open&&ui.page==='setup'){dispatch('title');return}
  if(tag==='INPUT'){
    if(e.code==='Enter'&&ui.page==='setup')dispatch('new')
    return
  }
  if(dialog.open||ui.page!=='game')return
  const keys=['town','teams','maze','store','money','book']
  const action=e.code==='Space'&&tag!=='BUTTON'?'review':e.code==='KeyZ'?'undo':e.code==='KeyY'?'redo':
    e.code==='Escape'?'open:menu':e.code==='F1'?'open:guide':/^Digit[1-6]$/.test(e.code)?'go:'+keys[Number(e.code[5])-1]:''
  if(action){
    e.preventDefault()
    dispatch(action)
  }
})
file.addEventListener('change',async()=>{
  const f=file.files?.[0]
  if(!f)return
  try{
    if(f.size>300000)throw Error('Размер файла превышает 300 КБ.')
    ui.pendingImport=parseRun(await f.text(),true)
    ui.startOver=false
    writeNew()
    render()
    if(!ui.pendingImport)notify('Партия открыта.')
  }catch(e){notify('Не удалось открыть партию. '+(e instanceof Error?e.message:''),true)}
})
let hover=0
function hideTip(){
  window.clearTimeout(hover)
  pop.hidden=true
}
document.addEventListener('pointerover',e=>{
  hideTip()
  const target=(e.target as HTMLElement)?.closest<HTMLElement>('[data-tip]')
  if(!target||e.pointerType!=='mouse'||!target.dataset.tip)return
  const text=target.dataset.tip
  hover=window.setTimeout(()=>{
    if(!target.isConnected||!target.matches(':hover'))return
    const r=target.getBoundingClientRect()
    pop.textContent=text
    pop.hidden=false
    const b=pop.getBoundingClientRect()
    const x=Math.min(innerWidth-b.width-10,Math.max(10,r.left+r.width/2-b.width/2))
    const y=r.top-b.height-8>5?r.top-b.height-8:Math.min(innerHeight-b.height-8,r.bottom+8)
    pop.style.left=x+'px'
    pop.style.top=y+'px'
  },480)
})
document.addEventListener('pointerout',hideTip)
document.addEventListener('scroll',hideTip,true)
window.addEventListener('blur',hideTip)
window.addEventListener('resize',hideTip)
window.addEventListener('error',()=>notify('Возникла ошибка. Последняя запись доступна в меню.',true))
render()
