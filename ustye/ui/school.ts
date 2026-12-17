import { play } from '../sim/game'
import { currentRequest, completedDeal } from '../sim/contracts'
import { team } from '../sim/core'
import { dayBlock } from '../sim/master'
import { retryTest, schoolResult, targetFor } from '../sim/school'
import { s, ui, run, base, clear, openDialog, go, pickTeam, save, loadRun, top, app, dialog } from './state'
import { B, I, aside, chip, face, modal, more, note, small, split, sub } from './common'
import { lesson, lessons, manifest, type Step } from './lessons'

export function handbook(){
  const show=ui.page==='game'&&run.school&&s.t<=3
  return modal('Книга двора · всегда под рукой','Справочник старшины',
    lessons.map(([title,text],i)=>more((i+1)+' · '+title,note(text))).join('')+
    (show&&run.school?.off?note('Учебная осень сохранена. Можно вернуть подсказки для текущей даты.'):''),
    (show?B('teach:resume','Вернуться к уроку','btn teal'):'')+B('close','Закрыть','btn soft'),'medium')
}
const goals=()=>`Груз ≥ ${targetFor(base)} · запас на содержание без долга · «Стрижи» в строю, усталость ≤ 4`
const teacher=(l:Step)=>l.chapter===8?'Зачёт':'Эрла · '+l.chapter+' / 8'
export function schoolBar(){
  const l=lesson()
  if(!l)return ''
  if(run.school!.folded)return `<div class="tutor folded">${B('teach:fold','◆ Обучение · '+l.chapter+' / 8 · Развернуть','')}</div>`
  return `<div class="tutor"><div class="shell">
    ${face(23,39)}
    <div class="grow"><small>${teacher(l)} · ${lessons[l.chapter-1][0]}</small><b>${l.id==='exam'?goals():l.title}</b></div>
    ${B('teach:open',l.id==='result'?'Итоги и повтор':l.id==='exam'?'Условия':'Совет Эрлы '+I('arrow',15),'btn sm')}
    ${B('teach:fold','Свернуть','subtle')}
    </div></div>`
}
const coursePane=(l:Step)=>'lesson.'+l.id
function examResult(){
  const morning=play({...run,turns:run.turns.slice(0,2),draft:[]})
  const {r,people,max,ready,guard,cash,goal,cargo,passed}=schoolResult(morning,base)
  const check=(ok:boolean,text:string)=>split(text,chip(ok?'Да':'Нет',ok?'ok':'risk'),'fact')
  const buyer=currentRequest(base,0)
  const previous=run.school?.previous
  const comparison=previous?sub('Прошлая попытка → эта')+
    ['Груз','Касса','Долг','Усталость в строю до'].map((label,i)=>
      split(label,previous[i]+' → '+[r.posted,r.cash,r.debt,max][i],'fact')).join(''):''
  const evening=!team(s,0).gone&&!dayBlock(s,'word',0)
  return aside(passed?'Все три цели достигнуты. Можно продолжать осень.':'Сентябрь позади. Разберём, что изменить на второй попытке.',passed?'teal':'warn')+
    check(cargo,'Товар · '+r.posted+' из '+goal)+
    check(cash,'Остаток '+r.cash+' при содержании '+guard+' · долг '+r.debt)+
    check(ready,'«Стрижи» · здоровы '+people.length+' · усталость до '+max+' / 4')+
    note('Взнос '+r.levy+' / '+r.quota+'. '+(r.seal==='yes'?'Месячный рубеж пройден.':'За пропуск срока потеряно доверие. Недобор придётся наверстать.')+
      (buyer?' «'+buyer.title+'» · '+(completedDeal(base,buyer)==='win'?'оплачено.':'сорвано.'):' Подряд не подписан.'))+
    (!cargo?note('Сравните, сколько товара принёс каждый. Проверьте раздел жилы, отказы и срок возврата. На отдыхе отряд ничего не сдаёт.'):'')+
    (!cash?note('Сначала заложите содержание, затем выберите покупки. Аванс даёт деньги сегодня, но увеличивает долг.'):'')+
    (!ready?note('Для следующей попытки проверьте обычный промысел вместо большого груза и возможность лечения. Усталость 5 ещё разрешает выход, но почти не оставляет запаса.'):'')+
    (!run.draft.length?B('open:examRetry','Переиграть 21–30 сентября','btn soft full'):note('Для повтора сначала отмените распоряжения октября.'))+
    comparison+manifest(2)+
    sub('Что дальше')+note(s.end?s.reason:'Дальше ещё 60 дней этой же осени. Октябрьские цели накопительные. Снова есть две декады на подпись покупателю.')+
    (evening?aside('Теперь доступен личный день. Посмотрите результат вечера по людям перед решением. После нового приказа для повтора сентября придётся отменить его. '+small('open:personal.word','Сравнить у стола'),'teal'):'')
}
export function examRetry(){
  return modal('Те же условия','Вернуться к утру 21 сентября?',
    note('В этой ячейке останутся первые две декады со всеми решениями. Итог третьей заменит новая попытка. Можно скачать нынешнюю запись перед повтором.')+small('download','Скачать эту попытку'),
    B('close','Оставить итог','btn soft')+B('teach:retry','Переиграть','btn primary'))
}
let answer=-1
let focusStep=false
let returnToTutor=false
export function lessonPane(){
  const l=lesson()
  if(!l)return handbook()
  const q=l.quiz,correct=q&&answer===q.correct
  const label=l.id==='result'?(s.end?'К итогу':'Продолжить осень'):l.id==='debrief'?'К зачёту':l.id==='exam'?'Взять дело в свои руки':q?'Дальше':'Показать действие'
  const controls=q&&!correct?'':B('teach:next',label+' '+I('arrow',16),'btn primary')
  return modal('Первый месяц · '+l.chapter+' / 8 · '+lessons[l.chapter-1][0],l.title,
    `<div class="coach">
      <div class="lesson-ribbon">${lessons.map((_,i)=>'<i class="'+(i<l.chapter?'inked':'')+'"></i>').join('')}</div>
      ${l.id==='result'?examResult():l.detail}
      ${q?`<div class="answers">${q.options.map((x,i)=>B('answer:'+i,x,'btn soft'+(answer===i?correct?' success':' miss':''))).join('')}</div>
      ${answer<0?'':aside((correct?'<b>Верно.</b> ':'Попробуйте ещё раз. ')+q.why,correct?'teal':'warn')}`:''}
      ${l.id==='accounts'?note('Около 35–45 минут на восемь уроков. Вы можете исследовать двор свободно. Кнопка «Совет Эрлы» возвращает к текущему делу. Перед подтверждением приказа видны цена и последствия. Сворачивание подсказок по умолчанию убирает этот расчёт. Автозапись хранит урок вместе с партией.'):''}
      </div>`,
    small('open:handbook','Справочник')+(l.id==='result'?'':small('open:leaveSchool','Пропустить обучение'))+controls,'medium')
}
export function leaveSchool(){
  return modal('Первый месяц старшины','Продолжить самостоятельно?',
    note('Осень, приказы и деньги сохранятся. Подсказки можно вернуть через «Как играть» → «Справочник старшины» до конца зачёта.'),
    B('close','К уроку','btn soft')+B('teach:leave','Без подсказок','btn primary'))
}
function markRead(id:string){
  const marks=run.school!.marks
  if(!marks.includes(id)){
    marks.push(id)
    save()
  }
}
function openLesson(){
  const l=lesson()
  if(!l)return
  answer=-1
  clear()
  openDialog(coursePane(l))
}
export function schoolAction(op:string,v:string){
  const x=run.school
  if(!x||ui.page!=='game')return
  const l=lesson()
  if(op==='answer'){
    if(l?.quiz)answer=Number(v)
    return
  }
  switch(v){
  case 'resume':x.off=false;x.folded=false;save();openLesson();return
  case 'open':openLesson();return
  case 'fold':x.folded=!x.folded;save();return
  case 'leave':x.off=true;save();clear();return
  case 'retry':loadRun(retryTest(run),ui.slot,false,true);openLesson();return
  }
  if(!l||v!=='next')return
  if(l.quiz){
    if(answer!==l.quiz.correct)return
    markRead(l.id);openLesson();return
  }
  if(l.id==='result'){x.off=true;save();clear();if(s.end)openDialog('ending');return}
  if(l.id==='debrief'){markRead('exam');openLesson();return}
  clear()
  if(l.id==='exam'){go('town');return}
  switch(l.where){
  case 'contracts':ui.chapter='contracts';go('book');break
  case 'money':go('money');break
  case 'teams':pickTeam(0);go('teams');break
  case 'stock':if(ui.selected!==0)pickTeam(0);ui.shelf='goods';go('store');break
  case 'bell':pickTeam(0,3);ui.mode='work';go('maze');break
  case 'map':if(ui.selected!==0)pickTeam(0);go('maze');break
  default:if(l.where)openDialog(l.where)
  }
  focusStep=true
}
export function observedStep(previous:Step|undefined,key:string){
  if(!previous||!run.school||run.school.off)return
  returnToTutor=previous.target===key&&!top()&&!key.startsWith('route:')&&!key.startsWith('order:')
  if(previous.read&&previous.target===key&&
    (previous.id!=='odds'||ui.selected===0&&ui.route===3))markRead(previous.id)
  if(previous.target===key&&key!=='seal'&&!previous.read&&
    (key.startsWith('order:')||key.startsWith('route:')))focusStep=true
}

// Keep the dock outside the playing field. Only relevant native dialogs
// receive a way back to the current lesson. No interception of game commands.
export function lightStep(){
  const l=lesson()
  const jump=focusStep,back=returnToTutor
  focusStep=false;returnToTutor=false
  app.querySelectorAll('.lesson-target').forEach(el=>el.classList.remove('lesson-target'))
  if(!l||run.school!.folded)return
  const dock=app.querySelector('.dock')
  if(back&&dock&&getComputedStyle(dock).position!=='sticky'){
    app.querySelector('.tutor')?.scrollIntoView({block:'start',behavior:'instant'})
  }
  const scope=top()?dialog:app
  const target=l.target?[...scope.querySelectorAll<HTMLElement>('[data-a]')].find(x=>
    x.dataset.a===l.target&&(l.id!=='odds'||x.closest('.planner'))):null
  const modal=top()
  if(modal&&!['lesson','leaveSchool','handbook','examRetry','ending'].includes(modal.split('.')[0])&&
    (target||['hero.0','letter.milen','site.clinic','gate','letter.stall','master','receipts','odds.try'].includes(modal)||
      modal.startsWith('tale.')||modal.startsWith('report.'))){
    const header=dialog.querySelector('.pane>header')
    if(header&&l.id!=='exam')header.insertAdjacentHTML('afterend',
      `<div class="coach-return"><span>${teacher(l)} · ${l.title}</span>${B('teach:open',l.id==='result'?'Итоги и повтор':'К уроку','btn sm soft')}</div>`)
  }
  if(!target||l.where==='map'&&l.id!=='neighbour'&&ui.selected!==0||
    l.id==='odds'&&(ui.selected!==0||ui.route!==3))return
  target.classList.add('lesson-target')
  if(!jump)return
  for(let el=target.parentElement;el;el=el.parentElement)if(el instanceof HTMLDetailsElement)el.open=true
  target.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})
  if(!modal&&dock&&getComputedStyle(dock).position==='sticky'){
    const gap=target.getBoundingClientRect().top-dock.getBoundingClientRect().bottom
    if(gap<14)window.scrollBy(0,gap-14)
  }
  target.focus({preventScroll:true})
}
