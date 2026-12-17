import type { Run, Start, Order, State, Team } from '../sim/types'
import { crews, team } from '../sim/core'
import { version } from '../sim/data'
import { defaults, newRun, newSeason } from '../sim/new'
import { applyPlan, finish, parseRun, play, maxCommands, labelSafe } from '../sim/game'
import { lineUp, ledger } from '../sim/travel'

export type Screen = 'town'|'teams'|'maze'|'store'|'money'|'book'
export type Page = 'title'|'setup'|'game'
export type Chapter = 'letters'|'contracts'|'repute'|'history'
export type Shelf = 'goods'|'sites'
export const app=document.querySelector<HTMLElement>('#app')!
export const dialog=document.querySelector<HTMLDialogElement>('#dialog')!
export const pop=document.querySelector<HTMLElement>('#pop')!
export const hint=document.querySelector<HTMLElement>('#hint')!
export const file=document.querySelector<HTMLInputElement>('#import')!
export const ui={
  page:'title' as Page, screen:'town' as Screen, chapter:'letters' as Chapter, shelf:'goods' as Shelf,
  setup:{...defaults}, selected:0, route:1, mode:'work' as Order, via:-1, spare:false,
  modals:[] as string[], reserve:[] as number[], tags:true, sales:false, history:-1,
  filter:'all', slot:1, relocated:0, audio:false, motion:true, compact:false, failures:0, storage:true,
  redo:[] as string[][], welcome:true, pendingImport:null as Run|null, chooseSlot:0, startOver:false,
}
export let run:Run=newRun()
export let base:State=newSeason()
export let s:State=base
export let routes=lineUp(s)
export let figures=ledger(s,routes)
export const selected=():Team|undefined=>crews(s).find(t=>t.id===ui.selected)
export const top=()=>ui.modals.at(-1)||''
export function openDialog(name:string){
  if(name===top())return
  if(ui.modals.includes(name))ui.modals.splice(ui.modals.indexOf(name)+1)
  else ui.modals.push(name)
}
export function swap(name:string){ui.modals.pop();openDialog(name)}
export const clear=()=>{ui.modals=[]}
export function pickTeam(id=ui.selected,dest?:number){
  const g=team(s,id)
  const current=g&&!g.gone?g:crews(s)[0]
  ui.selected=current?.id??-1
  ui.route=dest??current?.route??0
  ui.mode=current?.order??'work'
  ui.via=current&&current.route===ui.route?current.via:-1
  ui.spare=current?.backup??false
  if(dest!==undefined&&['train','rest'].includes(ui.mode))ui.mode='work'
}
export function go(screen:Screen){
  clear()
  ui.page='game'
  ui.screen=screen
}
export function refresh(){
  routes=s.end?[]:lineUp(s)
  figures=ledger(s,routes)
  if(!selected())pickTeam()
  ui.reserve=ui.reserve.filter(id=>s.folks.some(x=>x.id===id&&x.status==='camp'))
}
const prefix='ustye.autumn.'+version+'.'
const local=new Map<string,string>()
const transient=new Set<string>()
const slotKey=(id:number)=>'slot.'+id
export const temporary=(id:number)=>!ui.storage||id>4
export const slots=[1,2,3,4]
let lastText=''
function read(key:string){
  if(transient.has(key))return local.get(key)||''
  if(ui.storage)try{
    const x=localStorage.getItem(prefix+key)||''
    local.set(key,x)
    return x
  }catch{ui.storage=false}
  return local.get(key)||''
}
function write(key:string,value:string){
  local.set(key,value)
  if(ui.storage&&!transient.has(key))try{
    localStorage.setItem(prefix+key,value)
    return true
  }catch{ui.storage=false}
  if(key.startsWith('slot.'))transient.add(key)
  return false
}
// Compare the exact bytes that were presented for replacement, including an
// unreadable file. Reopening the dialog lets the player review a newer version.
let inspected=''
export function proposeSlot(id:number){
  ui.chooseSlot=id
  inspected=read(slotKey(id))
}
export function canReplace(){
  return ui.chooseSlot>0&&read(slotKey(ui.chooseSlot))===inspected
}
export const fetchOption=(key:string)=>read('preference.'+key)
export const storeOption=(key:string,value:string)=>write('preference.'+key,value)
export function getSlot(id:number){
  const raw=read(slotKey(id))
  if(raw)try{return parseRun(raw)}catch{return false}
  return null
}
export const copySave=(id:number)=>{
  if(getSlot(id)!=null)throw Error('Эта ячейка занята.')
  write(slotKey(id),JSON.stringify(run))
}
export function legacySlots(){
  try{return slots.filter(id=>!!localStorage.getItem('ustye.autumn.1.slot.'+id))}
  catch{return []}
}
export function exportLegacy(id:number){
  const raw=localStorage.getItem('ustye.autumn.1.slot.'+id)
  if(!raw||raw.length>300000)throw Error('Запись прежнего выпуска недоступна.')
  const r=JSON.parse(raw)
  if(r.version!==1||!Array.isArray(r.turns)||!r.start?.name)throw Error('Повреждённая запись.')
  download(r)
}
export const emptySlot=()=>slots.find(id=>!read(slotKey(id)))||0
const last=Number(read('last'))
ui.slot=slots.includes(last)?last:1
ui.compact=read('compact')==='yes'
ui.motion=read('motion')!=='no'
ui.welcome=!read('tour')
export const rememberUI=()=>{
  write('compact',ui.compact?'yes':'no')
  write('motion',ui.motion?'yes':'no')
  if(!ui.welcome)write('tour','seen')
}
export function save(){
  let key=slotKey(ui.slot)
  const raw=read(key),next=JSON.stringify(run)
  if(raw!==lastText&&raw!==next){
    // A second tab closed a turn or reused the slot. Keep both versions.
    ui.relocated=ui.slot
    ui.slot=emptySlot()||slots.length+1
    key=slotKey(ui.slot)
    if(ui.slot>4){
      slots.push(ui.slot)
      transient.add(key)
    }
  }
  lastText=next
  const persisted=write(key,next)
  if(persisted)write('last',String(ui.slot))
  return persisted
}
export function warnClose(){
  return transient.size>0
}
export function loadRun(source:Run,slot:number,resume=false){
  const start=play(source,false)
  const current=applyPlan(start,source.draft)
  run=structuredClone(source)
  ui.redo=[]
  ui.slot=slot
  ui.relocated=0
  lastText=read(slotKey(slot))
  base=start;s=current
  ui.reserve=[];ui.history=-1;ui.filter='all';ui.chapter='letters';ui.shelf='goods'
  ui.pendingImport=null;ui.startOver=false;ui.chooseSlot=0
  ui.sales=false
  pickTeam(0);refresh();go('town')
  // Opening a save must not reserialize it. JSON key order can change after
  // validation, causing another tab to see a change where there was none.
  if(!resume)save()
  else if(!temporary(ui.slot))write('last',String(ui.slot))
  if(s.end)openDialog('ending')
}
export function separateSlot(source:Run){
  const id=emptySlot()
  if(temporary(ui.slot)||!id||id===ui.slot||!getSlot(ui.slot))throw Error('Для новой попытки нужна свободная ячейка. Скачайте партию в файл.')
  if(!write(slotKey(id),JSON.stringify(source)))throw Error('Не удалось сохранить отдельную попытку.')
  loadRun(source,id)
  return id
}
export function createSeason(slot:number){
  const setup:Start={...ui.setup}
  setup.name=labelSafe(setup.name)||defaults.name
  setup.seed=labelSafe(setup.seed)||defaults.seed
  loadRun(newRun(setup),slot)
}
export function plan(commands:string[],redo=false){
  if(!commands.length)return
  if(run.draft.length+commands.length>maxCommands)throw Error('Слишком много распоряжений в одной декаде.')
  const next=applyPlan(s,commands)
  if(!redo)ui.redo=[]
  run.draftSlices??=run.draft.map(()=>1)
  run.draftSlices.push(commands.length)
  run.draft.push(...commands)
  s=next
  refresh();save()
}
export function undo(all=false){
  if(!run.draft.length)throw Error('Эта декада только началась.')
  const n=all?run.draft.length:run.draftSlices?.pop()||1
  if(all)run.draftSlices=[]
  ui.redo.push(run.draft.splice(-n))
  s=applyPlan(base,run.draft)
  pickTeam();refresh();save()
}
export function redo(){
  const cmds=ui.redo.at(-1)
  if(!cmds)throw Error('Возвращать нечего.')
  plan(cmds,true)
  ui.redo.pop()
  pickTeam()
}
export function nextTurn(){
  const next=finish(s)
  run.turns.push(run.draft)
  run.draft=[];run.draftSlices=[];ui.redo=[]
  base=s=next
  ui.history=-1;ui.filter='all'
  pickTeam();refresh();save()
}
export function download(source:Run){
  const filename='Устье · '+source.start.name+' · '+Math.min(90,source.turns.length*10)+' дн.json'
  downloadText(filename,JSON.stringify(source,null,2))
}
export function exportRaw(id:number){
  const raw=read(slotKey(id))
  if(!raw)throw Error('Запись недоступна.')
  downloadText('Устье · исходная запись '+id+'.json',raw)
}
function downloadText(filename:string,raw:string){
  const ref=URL.createObjectURL(new Blob([raw],{type:'application/json'}))
  const a=document.createElement('a')
  a.href=ref
  a.download=filename
  a.click()
  window.setTimeout(()=>URL.revokeObjectURL(ref),1500)
}
let timer=0
export function notify(msg:string,warning=false){
  hint.textContent=msg
  hint.className=warning?'notice error':'notice'
  if(dialog.open)dialog.appendChild(hint)
  else document.body.appendChild(hint)
  window.clearTimeout(timer)
  timer=window.setTimeout(()=>{hint.className=''},warning?5300:3000)
}
