import type { Team, Preview, Vow } from '../sim/types'
import { d10, idle, meetLeft, party, person, shortDate } from '../sim/core'
import { axes, folk, risks } from '../sim/data'
import { siteName } from '../sim/maze'
import { offerWord, openWord, requestsByKind, requestsForWord, voices, vowAt,
  vowBarrier, vowTask, vowTitle, wordStop } from '../sim/vows'
import { routes, s } from './state'
import { B, C, I, aside, chip, empty, face, h, modal, note, small, words } from './common'

const answer=(v:Vow)=>v.result==='kept'?chip('Сдержано','ok'):v.result==='broken'?chip('Нарушено','risk'):
  v.result==='void'?chip('Снято'):chip('До '+shortDate(v.due),v.due===s.t?'risk':'')
const summary=(v:Vow)=>words([s.names[v.who],vowTitle(v)])
const testimony=(v:Vow)=>B('open:vow.'+v.who,`${face(v.who,49)}<span class="grow">
  <b>${summary(v)}</b><small>${vowTask(s,v)}</small></span>${answer(v)}${I('chevron',16)}`,'rowbtn')
export function wordLedger(){
  const ready=requestsForWord(s),given=s.vows.slice().reverse()
  return modal('После спуска · Личные просьбы','Слово старшины',
    note('Спросите о том, ради чего человек здесь. Обещание займёт одну встречу. В месяц можно дать одно слово. Молчание ничем не обязывает.')+
    (given.length?h('Рукопожатия')+given.map(testimony).join(''):'')+
    (!s.end?h('У крыльца',chip('Свободных встреч · '+meetLeft(s)))+
      (ready.length?(wordStop(s)?aside(wordStop(s),'','quill'):'')+ready.map(testimony).join(''):
        empty(s.t>=8?'Для новой просьбы нужно хотя бы две декады до ледостава.':'Люди заговорят после первого возвращения, когда откроется нужная дорога.')):''),
    small('open:people','Все знакомые')+B('close','Закрыть','btn soft'),'medium')
}
export function wordLink(id:number){
  const v=vowAt(s,id)||offerWord(s,id)
  return v?B('open:vow.'+id,I('quill',15)+' '+(vowAt(s,id)?vowTitle(v):'Просьба · '+vowTitle(v))+' '+answer(v),'btn soft sm'):''
}
function outlook(v:Vow){
  const g=party(s,v.who)
  const r=g&&routes.find(x=>x.g.id===g.id)
  if(!r)return {warn:true,say:'Сейчас нет отряда. Верните в строй, пока не истёк срок.'}
  if(r.g.missing)return {warn:true,say:'Отряд не вернулся. Сначала нужен поиск.'}
  const obstacle=r.view.hold?'Отряд остаётся наверху.':r.view.stop||vowBarrier(s,v,r.view.job)
  return obstacle?{warn:true,say:obstacle}:{warn:false,say:'План подходит. Нужен успех с грузом к '+shortDate(r.view.job.due)+
    '. Шанс выполнить цель · '+r.view.clear+'%.'+(v.kind==='silver'&&r.view.job.due>s.t?' В день возвращения снова проверьте весы.':'')}
}
export function promiseNotice(review=false){
  if(s.end)return ''
  const v=openWord(s)
  if(v){
    const x=outlook(v)
    return B('open:vow.'+v.who,`${face(v.who,review?40:32)}<span class="grow"><b>${s.names[v.who]} · слово до ${shortDate(v.due)}</b><small>${x.say}</small></span>${I('chevron',15)}`,
      'rowbtn'+(review?'':' bulletin')+(x.warn&&s.t===v.due?' urgent':''))
  }
  if(review||wordStop(s))return ''
  const available=requestsForWord(s)
  return available.length?B('open:words',I('quill',19)+'<span class="grow"><b>Личные просьбы · '+available.length+'</b><small>Кому дать слово в этом месяце</small></span>'+I('chevron',15),'rowbtn bulletin'):''
}
function plans(v:Vow){
  const g=party(s,v.who)
  if(!g)return B('open:gate','К резерву','btn soft sm')
  const kit=requestsByKind[v.kind].good
  const assign=v.kind==='guide'&&g.type==='house'&&idle(g)&&g.members.includes(v.other)&&g.lead!==v.other&&!person(s,v.other).injured
  return `<div class="row wraps">
    ${assign?C('lead.'+g.id+'.'+v.other,'Старший · '+s.names[v.other],'btn sm teal','Поменять ведущего в отряде'):''}
    ${v.kind==='silver'&&s.policy!=='now'?C('weight.now','Платить сразу','btn sm teal','Меняет расчёт для всего двора. Нужны свободные монеты на весах.'):''}
    ${kit&&idle(g)&&g.type!=='free'?B('stock:'+g.id,'Снаряжение','btn sm soft'):''}
    ${B((g.missing?'team:':'plan:')+g.id,'«'+g.name+'» · '+(g.missing?'поиск':'выход')+' '+I('arrow',15),'btn sm soft')}</div>`
}
export function conversation(id:number){
  const signed=vowAt(s,id)
  const v=signed||offerWord(s,id)
  if(!v)return wordLedger()
  const t=s.tales[v.origin],info=requestsByKind[v.kind],progress=!v.result&&outlook(v)
  const reward='Отряду с этим искателем «'+axes[info.axis]+'» +1 до зимы. Бонусы за слово на один и тот же показатель не суммируются.'+
    (v.kind==='guide'?' Сыгранность пары +2.':'')+' Настроение +10, доверие искателей +3, старшине 3 опыта.'
  return modal((signed?'Дано · '+d10(v.start):'Личная просьба')+' · '+s.names[id],vowTitle(v),
    `<div class="hero-intro">${face(id,96)}
      <div><small>${folk(id).job} · ${folk(id).base}</small>
      <p>«${voices[id][1]}»</p>${small('open:tale.'+v.origin,'После выхода · '+siteName(t.route)+' · '+risks[t.result.kind])}</div></div>
    ${h('Уговор',answer(v))}
    <p><b>${vowTask(s,v)}</b> В зачёт идёт выход с этим искателем, начатый после разговора. До срока включительно нужно выполнить цель и вернуться с добычей.</p>
    ${v.result?aside((v.result==='kept'?'«'+v.answer+'»':v.answer)+' '+(v.proof!==undefined?small('open:tale.'+v.proof,'Возвращение · '+shortDate(v.decided!)):''),v.result==='kept'?'teal':'warn','quill'):''}
    ${progress?aside(progress.say,progress.warn?'warn':'teal',progress.warn?'caution':'flag')+(signed?plans(v):''):''}
    ${!v.result||v.result==='kept'?note('<b>'+(v.result?'Слово сдержано.':'Если сдержать слово.')+'</b> '+reward):''}
    ${!v.result||v.result==='broken'?note('<b>'+(v.result?'Обещание нарушено.':'Если подвести.')+'</b> Настроение −20, доверие искателей −5. До зимы человек откажется идти «До отказа».'):''}
    ${!signed&&wordStop(s)?aside(wordStop(s),'warn','quill'):''}`,
    small('open:words','Все просьбы')+(signed?B('open:hero.'+id,'О человеке','btn soft'):
      C('vow.'+id,I('quill',16)+' Дать слово · 1 встреча','btn primary','Срок до '+shortDate(v.due)+' включительно.',wordStop(s))),'medium')
}
export function reminderOnMap(g:Team,view:Preview){
  const v=openWord(s)
  if(!v||!g.members.includes(v.who))return ''
  const issue=view.hold?'Без похода обещание не выполнить.':view.stop||vowBarrier(s,v,view.job)
  const ready=v.kind==='silver'&&view.job.due>s.t?'При оплате в день возврата.':'Подходит, если вернутся с добычей.'
  return aside(small('open:vow.'+v.who,s.names[v.who]+' · до '+shortDate(v.due))+' '+(issue||ready),issue?'warn':'teal','quill')
}
