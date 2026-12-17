import { defaultSignature, rollNames } from './heritage'
import type { Run, Start, State } from './types'
import { book, person, practice, pressure, remember } from './core'
import { starts, version } from './data'
import { growPeople, squad } from './people'
import { give, newStreet } from './town'
import { preparePaths, tide } from './maze'
import { freePlans } from './forecast'

export const schoolSeed='Речной дозор 114'
export const defaults: Start={seed:'Холодная',name:defaultSignature(8),portrait:8,mode:'charter',origin:'ink'}
export const newRun = (start:Start=defaults):Run=>({version,start:{...start},turns:[],draft:[]})

export function newSeason(start:Start=defaults){
  const origin=start.origin
  const s:State={
    emblems:[],homes:[],transfers:[],pools:[],vows:[],start:{...start},names:rollNames(start),t:0,cash:starts[start.mode].cash,debt:0,overdue:0,quota:starts[start.mode].goal,
    collected:0,toll:0,master:{history:[],days:[],level:1,xp:0,points:0,ink:0,word:0,craft:0,talent:'',sessions:0,done:0,wages:0},
    street:newStreet(),folks:growPeople(),teams:[
      squad(0,'Стрижи','house',[0,1,2,3],1),squad(1,'Крачки','free',[5,10],1)
    ],
    kit:[],serial:0,routes:[],pairs:{},trust:{free:42,locals:46,guild:52,lord:44},records:[],trades:[],reports:[],tales:[],
    replies:[],effects:[],stamps:{},policy:'normal',grain:0,lost:0,surprises:0,wounded:0,deaths:0,exits:0,weather:'low',
    latest:1,end:'',reason:''
  }
  s.master[origin]=1
  s.weather=tide(s)
  s.routes=preparePaths(s)
  practice(s,[0,1,3],4)
  practice(s,[0,1,2,3],1)
  practice(s,[5,10],4)
  person(s,2).memory.push({turn:0,text:'Привели на крыльцо с промокшими тюками. Кирра позвала на помощь.'})
  remember(s,person(s,3),'Почти год держим с Киррой одну верёвку.')
  give(s,'rope',1,3,null,'Запас гильдии')
  give(s,'seal',1,2,null,'Запас гильдии')
  if(origin==='ink')give(s,'cloak',2,3,null,'От хранителя карт')
  if(origin==='craft'){
    s.street.forge.xp=4
    give(s,'iron',2,3,null,'Брегда из Заречья')
  }
  if(origin==='word'){
    s.trust.free+=8
    person(s,11).status='loose'
    person(s,11).available=0
  }
  book(s,'office','story','Грамота у брода','Дом в залоге на десять лет. До ледостава двору нужно перечислить '+pressure(s).goal+
    ' мон. из взносов и сохранить хотя бы один рабочий отряд на договоре.','charter')
  freePlans(s)
  return s
}
