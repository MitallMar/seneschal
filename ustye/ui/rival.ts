import { ownKey } from './homes'
import { names } from '../sim/heritage'
import { folk, levels } from '../sim/data'
import { numberWord, freeCash, lit, person, shortDate, team } from '../sim/core'
import { bidIssue, matchPrice, referral, termMet } from '../sim/rival'
import { places, xpWork } from '../sim/shops'
import { comparePerson } from './fitting'
import { s } from './state'
import { B, C, I, aside, bar, chip, cost, face, label, modal, note, small, sub } from './common'

export function bidNotice(review=false){
  const b=s.bid
  if(!b||b.result||s.end)return ''
  const ready=termMet(s,b)
  const soon=s.t>=b.due
  const hard=b.people.length>1
  const name=hard?'«'+team(s,b.source).name+'»':s.names[b.id]
  const text=ready?'Наши условия уже лучше':(soon?'Сегодня':'До '+shortDate(b.due))+' · '+places[b.site].n+' '+levels[b.grade]
  if(review){
    if(ready||!soon)return ''
    return aside(name+' · '+(hard?'весь отряд может уехать':'приглашение из-за горы')+'. '+
      'После расчёта решат, оставаться ли здесь. '+small('open:rival','Проверить условия'),'warn','group')
  }
  return B('open:rival',face(b.id,37)+'<span class="grow"><b>'+name+' · зовут на восток</b><small>'+text+'</small></span>'+I('chevron',15),
    'rowbtn bulletin'+(!ready&&soon?' urgent':''))
}
export function otherYard(){
  const b=s.bid!
  const p=person(s,b.id),g=team(s,b.source)
  const d=folk(p.id),region=places[b.site]
  const w=s.street[b.site],at=lit(s,b.site)
  const together=b.people.length>1
  const met=termMet(s,b)
  const price=matchPrice(s,b)
  const enabled=!s.end&&!b.result
  const amount=b.grade>at?xpWork.slice(Math.max(1,at),b.grade).reduce((a,c)=>a+c,0)-w.xp:0
  const fee=freeCash(s)
  return modal('Восточный вход · '+shortDate(b.start),s.names[p.id]+' · куда податься зимой',
    `<div class="hero-intro">${face(b.id,94)}
      <div>${label(d.job+' · «'+g.name+'»')}
        <p>«Там говорят, у них всё готово к зиме. А меня здесь у каждой лавки знают по имени. Вы хоть прочтите, что они предлагают».</p>
      </div></div>
      ${note('На торге соседи насчитали '+numberWord(b.proof,'удачный выход','удачных выхода','удачных выходов')+'. Столько их было в день приглашения.')}
      ${together?aside('Связка решает вместе. Если уйдут, то все сразу. '+names(s,b.people)+'.','warn','group'):note('Предложение одному человеку. Остальные сохранят свои договоры.')}
      ${!enabled?aside(b.text||'Сезон закончился раньше переговоров.',b.result==='left'?'warn':'teal','scroll'):
        `${sub(region.n+' '+levels[b.grade],chip('До '+shortDate(b.due),met?'ok':'amber'))}
          ${met?aside('Условие выполнено. При расчёте согласится остаться. Подъёмные не нужны.','teal','check'):
            `${note((at?'Сейчас '+levels[at]+'. Нужно ещё '+amount+' опыта.':'Сначала нужно открыть заведение.')+' Успеете к расчёту — никаких доплат. Подойдут и заказы этой декады.')}
            ${at?bar(w.xp,xpWork[at],'gold'):''}
            ${B('open:site.'+b.site,'Посмотреть заведение '+I('arrow',15),'btn teal sm')}`}
          ${note('Без улучшения или уговора придётся проститься. Гонец дождётся возвращения и выписки. Если договоритесь, у вас будет ещё декада на обычные просьбы.')}
          ${!met&&p.stake?aside('Если приглашаемый искатель купит здесь дом до срока, он тоже останется. '+ownKey(p),'teal','home'):''}
          ${!met?`${sub('Заплатить за зиму вперёд',chip('В кассе свободно '+fee))}
            ${note('Уговор снижает цену на 3 монеты за ступень. Личная поддержка снимает ещё 6. Деньги получит '+(together?'отряд.':'сам искатель.')+' Доверие искателей +3.')}
            ${C('counter','Заключить уговор '+cost(price,true),'btn primary','Погасить предложение соседей сегодня.',bidIssue(s))}`:''}
          ${sub('Написать рекомендацию')}
          ${note('Сразу освободить '+(together?'места всей связки':'место в отряде')+'. С востока пришлют '+referral+' монет за подготовку. Доверие искателей в итоге +8, можно позвать ещё одного специалиста.')}
          ${C('reference',together?'Отпустить весь отряд':'Отпустить с письмом','btn soft negative','Люди уезжают сразу. До печати можно отменить.',bidIssue(s,true))}`}`,
    small('open:hero.'+p.id,'Личное дело')+comparePerson(p.id)+B('close','Закрыть','btn soft'),'medium')
}
