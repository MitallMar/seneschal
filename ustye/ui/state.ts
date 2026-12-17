import type { Run, Start, Order, State, Team } from '../sim/types'
import { crews, team } from '../sim/core'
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
  filter:'all', slot:1, audio:false, compact:false, failures:0, storage:true,
  welcome:true, pendingImport:null as Run|null, chooseSlot:0, startOver:false,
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
const prefix='ustye.autumn.1.'
function read(key:string){
  try{return localStorage.getItem(prefix+key)||''}catch{ui.storage=false;return ''}
}
function write(key:string,value:string){
  try{localStorage.setItem(prefix+key,value);return true}catch{ui.storage=false;return false}
}
const slotKey=(id:number)=>'slot.'+id
export const slots=[1,2,3,4]
export function getSlot(id:number){
  const raw=read(slotKey(id))
  if(raw)try{return parseRun(raw)}catch{return false}
  return null
}
export const emptySlot=()=>slots.find(id=>!read(slotKey(id)))||0
ui.slot=Number(read('last'))||1
ui.compact=read('compact')==='yes'
ui.welcome=!read('tour')
export const rememberUI=()=>{
  write('compact',ui.compact?'yes':'no')
  if(!ui.welcome)write('tour','seen')
}
export function save(){
  if(!ui.storage)return false
  if(write(slotKey(ui.slot),JSON.stringify(run)))return write('last',String(ui.slot))
  return false
}
export function loadRun(source:Run,slot:number){
  const start=play(source,false)
  const current=applyPlan(start,source.draft)
  run=structuredClone(source)
  ui.slot=slot
  base=start;s=current
  ui.reserve=[];ui.history=-1;ui.filter='all';ui.chapter='letters';ui.shelf='goods'
  ui.pendingImport=null;ui.startOver=false;ui.chooseSlot=0
  ui.sales=false
  pickTeam(0);refresh();go('town');save()
  if(s.end)openDialog('ending')
}
export function createSeason(slot:number){
  const setup:Start={...ui.setup}
  setup.name=labelSafe(setup.name)||defaults.name
  setup.seed=labelSafe(setup.seed)||defaults.seed
  loadRun(newRun(setup),slot)
}
export function plan(commands:string[]){
  if(run.draft.length+commands.length>maxCommands)throw Error('Слишком много распоряжений в одной декаде.')
  const next=applyPlan(s,commands)
  run.draft.push(...commands)
  s=next
  refresh();save()
}
export function undo(all=false){
  if(!run.draft.length)throw Error('Эта декада только началась.')
  if(all)run.draft=[]
  else run.draft.pop()
  s=applyPlan(base,run.draft)
  pickTeam();refresh();save()
}
export function nextTurn(){
  const next=finish(s)
  run.turns.push(run.draft)
  run.draft=[]
  base=s=next
  ui.history=-1;ui.filter='all'
  pickTeam();refresh();save()
}
export function download(source:Run){
  const ref=URL.createObjectURL(new Blob([JSON.stringify(source,null,2)],{type:'application/json'}))
  const a=document.createElement('a')
  a.href=ref
  a.download='Устье · '+source.start.name+' · '+Math.min(90,source.turns.length*10)+' дн.json'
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
