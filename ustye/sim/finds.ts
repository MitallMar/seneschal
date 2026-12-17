import type { Discovery, Journey, Resolution, Site, State, Three, Trial } from './types'
import { book, dice, lit, rep, shortDate, team } from './core'
import { places } from './shops'

interface Proposal{
  action:string
  label:string
  price:number
  change:Three
  cargo:number
  detail:string
}
interface Find {
  title:string
  plate:number
  workshop?:Site
  technique?:string
  message:string
  pass:string
  offers:[Proposal,Proposal]
}
export const craftLesson=8
const sell=(n:number,change:Three):Proposal=>({action:'Поднять на торг',label:'Целый образец',price:6,change,cargo:n,
  detail:'При успехе груз дороже на '+n+'. Вещь уйдёт купцам, мастер не получит образец.'})
const teach=(name:string,change:Three):Proposal=>({action:'Передать мастеру',label:name,price:8,change,cargo:0,
  detail:'При успехе мастер получает свойство для новых вещей и '+craftLesson+' опыта. Если пока нет заведения, образец дождётся открытия.'})
export const finds:Record<Discovery,Find>={
  steel:{title:'Слиток с живыми жилами',plate:0,workshop:'forge',technique:'Узорчатая сталь',
    message:'«Держим щипцами. На холоде полосы ползут под окалиной. Нужна вторая цепь, если тащить целиком. Или скажите, как закалить край для Брегды».',
    pass:'Слиток вернётся в горн.',
    offers:[sell(200,[0,-1,-1]),teach('Закалить край',[0,-1,0])]},
  silver:{title:'Кудель против течения',plate:1,workshop:'loom',technique:'Серебряная нить',
    message:'«Поймали пряжу. Тянет так, что держимся за станок вдвоём. Можно выломать веретено. Тилле, думаю, хватило бы и одной прядки».',
    pass:'Пряжу унесёт в верхний колодец.',
    offers:[sell(150,[-1,0,-1]),teach('Смотать прядь',[-1,0,0])]},
  lamp:{title:'Что горит под водой',plate:2,workshop:'lab',technique:'Озёрный воск',
    message:'«У ступеней разбитая лампа. Внутри что-то растёт. Как пытались поднять, проснулись все огни на том берегу. Лотис говорил про зелёный воск, не это ли?»',
    pass:'Для огня под водой здесь нет ночи. Оставим его на ступени.',
    offers:[sell(250,[0,-1,-1]),teach('Снять каплю воска',[0,-1,0])]},
  islet:{title:'Один огонь на острове',plate:3,
    message:'«За дверью оказались люди. Трое на голом камне. Наши они или с той стороны, не разобрать. Поперёк воды можно пустить трос, если дадите ворот».',
    pass:'Чистильщики с другого склона уже идут кругом. Смогут добраться только утром.',
    offers:[
      {action:'Дать сигнал на восток',label:'Ответные огни',price:4,cargo:0,change:[1,0,0],
        detail:'Восточные увидят наших и станут бить в ответ. Путь +1. При удаче доверие искателей +5 и гильдии +4.'},
      {action:'Подать ворот и принять людей',label:'Переправа через озеро',price:10,cargo:250,change:[0,0,-2],
        detail:'При успехе спасём троих, примем их груз на 250. Доверие искателей +10 и гильдии +8. В стане останется проводник. До зимы поиск +3.'}]
  }
}
export const teaching=(s:State,id:Site)=>s.tales.find(x=>x.found?.reply===5&&x.found.success&&finds[x.found.find].workshop===id)?.found
export const technique=(s:State,id:Site)=>{
  const lesson=teaching(s,id)
  return lesson?finds[lesson.find].technique:''
}
export const knowHow='Свои новые вещи на ступень лучше, вплоть до VI, и служат на один выход дольше.'
export function onWatch(s:State){
  for(const g of s.teams){
    const j=g.active
    if(!j||g.gone||j.due!==s.t||j.route<5)continue
    const repeat=s.tales.some(x=>x.route===j.route&&x.result.kind!=='lost')
    const rescue=j.route===7&&repeat&&!s.tales.some(x=>x.found?.find==='islet'&&x.found.success)
    const weatherChange=s.routes[j.route].weather!==j.savedWeather
    j.find=rescue?'islet':j.route===5?'steel':j.route===6?'silver':
      weatherChange&&dice(s,'doorMessages.'+g.id,5)===0?'islet':'lamp'
    const a=finds[j.find]
    book(s,'road','story','«'+g.name+'» · '+a.title,
      'На перевалке записка. До '+shortDate(j.due)+' можно послать гонца. '+a.pass,'finding.'+g.id+'.'+s.t)
  }
}
export function findOption(j:Journey){
  return j.find&&(j.aid===5||j.aid===6)?finds[j.find].offers[j.aid-5]:undefined
}
export function delivered(s:State,j:Journey,result:Trial):Resolution|undefined{
  const x=findOption(j)
  const id=j.find
  if(!id||!x)return
  const story=finds[id],reply=j.aid===5?4:5
  const success=result.kind==='safe'||result.kind==='touch'
  let line=''
  if(id==='islet'){
    if(success){
      rep(s,'free',reply===5?10:5)
      rep(s,'guild',reply===5?8:4)
      if(reply===5){
        line='Трое доплыли по тросу вместе с тюками. Груз +250. Доверие искателей +10, гильдии +8. Проводник из спасённых до зимы помогает при поиске (+3).'
      }else line='На том берегу огонь ответил трижды. Лодка восточных приняла всех. Доверие искателей +5, гильдии +4.'
    }else line='Не удалось сблизиться. Чистильщики с того берега ещё в пути.'
  }else if(!success)line='Образец пришлось бросить, чтобы выбраться к свету.'
  else if(reply===4)line='Купцам передали всю находку. Дополнительный груз на '+result.recovery+'.'
  else{
    const w=story.workshop!
    line=places[w].n+' · '+story.technique+'. '+(teaching(s,w)?'Второй образец для подмастерьев.':
      lit(s,w)?knowHow:'Образец в кладовой до открытия.')+(lit(s,w)&&lit(s,w)<5?' Опыт +'+craftLesson+'.':'')
  }
  book(s,'road',success?'story':'down',team(s,j.team).name+' · '+story.title,line,story.workshop?'site.'+story.workshop:'people')
  return {find:id,reply,success,text:line}
}
export const ferryman=(s:State)=>s.tales.some(x=>x.found?.find==='islet'&&x.found.success&&x.found.reply===5)?3:0
