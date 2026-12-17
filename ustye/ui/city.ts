import { names } from '../sim/heritage'
import type { State } from '../sim/types'
import { activeFolk, crews, idle, shortDate, signed } from '../sim/core'
import { localRights, minimumOwners, roadClaims } from '../sim/city'
import { siteName, longRoute } from '../sim/maze'
import { plots, townOutcome } from '../sim/plots'
import { residents } from '../sim/settlers'
import { s } from './state'
import { B, I, aside, chip, empty, face, label, modal, more, note, small, sub, words } from './common'

const card=(ic:string,ok:boolean,title:string,detail:string)=>`<span class="city-stamp${ok?' pressed':''}">${I(ok?'check':ic,19)}
  <span><b>${title}</b><small>${detail}</small></span></span>`
export function rightsCard(){
  const {keys}=roadClaims(s),r=localRights(s)
  return B('open:city',card('home',r.papers,'Общая земля','Вкладчиков · '+r.owners+' · '+(r.opened?'открыто':'без отвода'))+
    card('group',keys===2,'Смена на глубине','Связки '+keys+' / 2')+I('chevron',17),'civic-row','Земля, вклады и люди на глубине')
}
function land(q:State){
  const r=localRights(q),d=q.deed
  const prompt=q.end?townOutcome(q):r.papers?'Землемер готов записать имена. Людям нужно остаться до зимы.':
    r.opened?'Общая стройка работает. Удержите до зимы хотя бы четверых вкладчиков.':
    d&&d.paid>=0?'Внесли всю сумму. Отвод откроют к 1 ноября.':
    d&&q.t<=6?'Внесите оставшуюся сумму по 10 ноября.':
    d||q.t>5?'Срок прошёл. Вкладчики сохранят деньги в своих заведениях.':
    q.t<3?'В октябре выберите один участок. Уже сейчас можно помочь искателям исполнить их личные цели.':
    'Землемер ждёт у крыльца до конца октября. Земля есть под одну общую стройку.'
  return `${sub('Общая земля',chip(r.papers?'Есть подписи':r.owners>=minimumOwners?'Нужна земля':'Имена · '+r.owners+' / 4',r.papers?'ok':''))}
    <div class="city-seals">
      ${B('open:plot',card('home',r.opened,d?plots[d.plot].title:'Отвод земли',r.opened?'Открыто':'К землемеру')+I('chevron',15),'rowbtn')}
      ${B('open:neighbors',card('group',r.owners>=4,'Вкладчики',r.owners+' в стане')+I('chevron',15),'rowbtn')}
    </div>
    ${note(prompt)}
    ${r.owners?more('Кто подписывает',residents(q).map(p=>B('open:hero.'+p.id,face(p.id,34)+
      '<span class="grow">'+q.names[p.id]+'</span>'+chip(shortDate(p.stake!.turn),'ok'),'rowbtn')).join('')):''}`
}
type Proof=ReturnType<typeof roadClaims>['claims'][number]
const showProof=(p:Proof)=>{
  const {g,x,valid,staying,need}=p
  return B('open:tale.'+p.index,face(x.lead,44)+'<span class="grow"><b>'+g.name+' · '+siteName(x.route)+'</b>'+
    '<small>'+shortDate(x.turn)+' · '+names(s,x.people)+'</small><small>'+
    (g.gone?'Отряд уехал':words(['В составе осталось '+staying.length+' из '+x.people.length,'требуется '+need]))+
    '</small></span>'+chip(valid?'В зачёт':'Состав потерян',valid?'ok':'risk')+I('chevron',16),'rowbtn')
}
function successors(q:State,proof:Proof[]){
  const p=proof[0]
  if(!p||proof.length>1||q.end)return ''
  if(longRoute(p.x.route)&&q.t>=8)return note('Новый дальний выход уже не успеет к зиме. Проверьте другие участки в записях.')
  const candidates=crews(q).filter(g=>g.id!==p.g.id&&idle(g)&&!g.agency&&activeFolk(q,g).length>=2&&
    activeFolk(q,g).every(a=>!p.x.people.includes(a.id)))
  if(!candidates.length)return note('Нужны другие люди. '+small('open:gate','Проверить у ворот')+'.')
  return sub('Кто мог бы сменить')+note('Посмотрите маршрут до решения. Вольным можно только предложить.')+
    '<div class="row wraps">'+candidates.map(g=>B('consider:'+g.id+'.'+p.x.route+'.work',g.name+' '+I('arrow',15),'btn soft sm')).join('')+'</div>'
}
export function city(){
  const {keys,proof,claims}=roadClaims(s)
  const other=claims.filter(t=>!proof.includes(t))
  const ready=s.collected>=s.quota&&!s.debt&&signed(s).length
  return modal('К грамоте · '+(s.end?'К ледоставу':'Первая осень'),'Земля и промысел',
    aside('Дом зависит от '+small('open:charter','условий гильдии')+'. '+(s.end?s.reason:ready?'Условия уже выполнены. Их нужно удержать до зимы.':'Проверка у последней барки.')+
      ' Даже при потере дома у жителей могут остаться земля и собственный промысел.','teal','scroll')+
    land(s)+
    sub('Смена на глубине',chip('Связки · '+keys+' / 2',keys===2?'ok':''))+
    note('Два отряда должны добыть товар на одном и том же участке с IV яруса. В тех двух походах люди не должны повторяться. На зиму в каждой связке остаётся не меньше половины тех, кто ходил, и хотя бы двое.')+
    (proof.map(showProof).join('')||empty('Пока нет выходов в зачёт.'+(s.end?'':' Начните со Сводов на IV ярусе.')))+
    successors(s,proof)+
    (other.length?more('Остальные выходы · '+other.length,other.map(showProof).join('')):'')+
    label('За пределами прототипа')+
    note('Залог действует десять лет. После семи годовых планов гильдия обещает выкупить отвод для жителей навсегда. Первую годовую отметку за одну осень не получить.'),
    small('open:neighbors','Книга вкладчиков')+B('close','Вернуться','btn primary'),'medium')
}
