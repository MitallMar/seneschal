import type { Run, State } from './types'
import { person } from './core'
import { defaults, newRun } from './new'
import { localRights } from './city'
import { completed } from './forecast'

// Fixed, legal histories. Each line contains a decade of the same commands as a normal save.
// No artificial resources, extra flags, guaranteed outcomes, or scenario-only balance changes.
const entries=[
  [
    'build.clinic reply.milen.ward agree.moss weight.now equip.1.0 equip.2.0 equip.3.0 order.0.2.press',
    'study.craft path.clinic.one build.bath hire.12 hire.14 form.12.14 buy.iron.2 order.0.4.work order.2.1.press',
    'talent.trade study.craft study.craft path.office.one path.homes.two path.forge.two path.market.two refine.forge hire.11 build.yard buy.iron.0 order.0.4.work order.2.0.press'
  ],
  [
    'build.clinic reply.milen.ward build.lab weight.now equip.1.0 equip.2.0 equip.3.0 order.0.3.press',
    'study.ink path.clinic.one agree.moss reply.stall.franchise order.0.4.work survey.4',
    'talent.pilot study.craft path.office.one path.homes.two path.forge.two path.lab.one hire.12 hire.14 form.12.14 build.bath study.craft buy.seal.0 buy.iron.2 order.0.4.press survey.4 order.2.0.press',
    'study.word path.inn.two path.market.two path.bath.one reply.levy.beds agree.load buy.iron.0 buy.rope.0 buy.seal.2 order.0.0.rest order.2.1.press',
    'reply.map.leaf build.yard buy.rope.2 order.0.7.light survey.7 order.2.0.work path.forge.two',
    'study.word signal.0.0 order.2.2.press reply.tihon.equal'
  ],
  [
    'build.clinic reply.milen.ward build.lab weight.now equip.1.0 equip.2.0 equip.3.0 order.0.3.press',
    'study.ink path.clinic.one agree.moss reply.stall.franchise order.0.4.work survey.4',
    'talent.pilot study.craft path.office.one path.homes.two path.forge.two hire.12 hire.14 form.12.14 build.bath buy.seal.0 buy.iron.2 order.0.4.work survey.4 order.2.0.press',
    'study.craft study.ink path.inn.two path.lab.one path.market.two reply.levy.beds agree.load buy.iron.0 buy.rope.0 buy.seal.2 order.0.4.press survey.4 order.2.1.press',
    'path.bath.one reply.map.leaf build.yard buy.seal.0 buy.rope.2 order.0.0.rest order.2.0.work study.word path.forge.two',
    'order.0.7.light survey.7 order.2.4.press survey.4 reply.tihon.equal',
    'study.word agree.white build.loom buy.seal.2 buy.cloak.2 order.2.1.press'
  ],
  [
    'build.clinic reply.milen.ward build.lab weight.now equip.1.0 equip.2.0 equip.3.0 order.0.3.press',
    'study.ink path.clinic.one agree.moss reply.stall.franchise order.0.3.work survey.3',
    'path.office.one hire.12 hire.14 form.12.14 talent.pilot study.craft buy.seal.0 order.0.4.light survey.4 order.2.1.press',
    'study.craft path.inn.two path.homes.two path.forge.two path.market.two reply.levy.beds agree.load buy.iron.0 order.0.4.press survey.4 order.2.0.press',
    'reply.map.leaf build.bath study.word buy.seal.0 buy.rope.0 order.0.0.rest order.2.0.press path.lab.one',
    'weight.normal order.0.7.light survey.7 order.2.1.light reply.tihon.equal',
    'study.word path.bath.one agree.white loan.10 repay.99 order.2.0.press',
    'path.office.one path.forge.two reply.last.iron build.yard weight.now buy.seal.2 buy.iron.2 buy.rope.2 order.0.7.light survey.7 order.2.1.press'
  ]
]

export const scenarios=[
  {seed:'Холодная',name:'Исвела',portrait:9,title:'Межевые колья',theme:'Земля и деньги',
    text:'На торгу судачат, будто откупщик уже прислал своего землемера. Пятеро искателей уже вложили в стан собственное серебро. Они хотят знать, что им останется после смены хозяина.',
    goal:'Сохранить дом и добиться общей записи на землю.',
    first:'Землемер на месте до конца октября. Выберите участок, оплатите его по 10 ноября и удержите до зимы хотя бы четверых вкладчиков.',
    action:'open:plot',label:'К землемеру'},
  {seed:'Холодная',name:'Корден',portrait:8,title:'Знакомый голос',theme:'Снаряжение и путь',
    text:'В прошлый раз «Стрижи» видели своё отражение в озере по ту сторону Белой двери. Ночью Кирре снилось, что отражение заговорило. И не её голосом.',
    goal:'Сохранить дом и ещё раз вернуться с добычей с VI яруса.',
    first:'Новому выходу к Белой двери нужны две декады. Осталось три. Проверьте прежний и запасной подходы, старшего, вещи и риск сдвига.',
    action:'plan:0',label:'К карте'},
  {seed:'Серая вода 52',name:'Олвира',portrait:9,title:'Один из четверых',theme:'Поиск и спасение',
    text:'Десять дней у подъёма стоят носилки. Утром трижды дёрнулась сигнальная верёвка. Чистильщики узнали условный знак Радко. Ещё успеем.',
    goal:'Удержать дом и вернуть Радко живым в стан.',
    first:'Сегодня решается исход поиска. Сравните силу поисковиков и сложность выноса. Учтите, что на ноябрьский взнос осталось две барки.',
    action:'team:0',label:'К «Стрижам»'},
  {seed:'Сырая',name:'Тенрик',portrait:8,title:'Последняя барка',theme:'Взнос и риск',
    text:'Перевозчик велел поднять парус, пока реку не сковало льдом. Не хватает 42 монет взноса. На берегу полные склады. «Стрижи» ещё не вернулись от Белой двери.',
    goal:'Сохранить дом за последние десять дней.',
    first:'Проверьте выход «Ветров», конкуренцию с другими отрядами и донесение от «Стрижей». Серебро из кассы гильдия вместо взноса не примет.',
    action:'plan:2',label:'К «Ветрам»'}
]
export const beginning=(n:number)=>entries[n].length
export function openStory(n:number):Run{
  const c=scenarios[n]
  if(!c)throw Error('Этой записи нет.')
  const r=newRun({...defaults,name:c.name,portrait:c.portrait,seed:c.seed})
  r.story=n
  r.turns=entries[n].map(line=>line.split(' '))
  return r
}
export function identify(r:Run){
  const n=r.story
  if(n==null||!scenarios[n]||r.turns.length<beginning(n))return -1
  const story=scenarios[n]
  if(r.start.seed!==story.seed||r.start.mode!=='charter'||r.start.origin!=='ink')return -1
  return entries[n].every((line,t)=>line===r.turns[t].join(' '))?n:-1
}
export function objective(s:State,n:number){
  if(n===0)return localRights(s).papers
  if(n===1)return s.tales.filter(x=>x.route===7&&completed(x.result)).length>=2
  if(n===2){
    const who=person(s,0)
    return ['hired','camp'].includes(who.status)&&!s.teams.some(g=>g.missing?.patient===0)
  }
  return s.end==='won'
}
