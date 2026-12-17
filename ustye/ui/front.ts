import type { Start, Origin, Mode, Run } from '../sim/types'
import { origins, starts } from '../sim/data'
import { d10, mark, pressure, signed } from '../sim/core'
import { play } from '../sim/game'
import { riverLink } from './river'
import { storyName } from './shorts'
import { rightsCard } from './city'
import { checking } from './intent'
import { logo } from './icons'
import { ui, s, temporary, warnClose, getSlot, emptySlot, slots, run } from './state'
import { B, I, IB, esc, small, face, note, modal, optionsOf, bar, label, chip, h, aside, metric, split, more, words } from './common'

export const audioKey=()=>IB('audio',ui.audio?'audio':'mute',ui.audio?'Выключить звуки':'Включить звуки','audio')
const slotText=(r:Run)=>(r.school?'Учебная · ':'')+r.start.name+' · '+(r.turns.length===9?'Ледостав':d10(r.turns.length))
const returnBtn=()=>ui.page==='title'?B('close','Закрыть','ghost'):B('dismiss','Вернуться','ghost')
const brands=`<div class="crest">${logo}<i></i><span>Гильдия искателей</span></div>`
const subtitle=(a:Start)=>words([origins[a.origin].name,starts[a.mode].title,'Осень «'+esc(a.seed)+'»'])
export function front(){
  const slot=getSlot(ui.slot)
  const setup=ui.page==='setup',a=ui.setup
  return `<main class="front${setup?' editing':''}"><div class="front-tools">${audioKey()}${IB('open:guide','help','Как играть')}${IB('full','window','Во весь экран')}</div>
    ${setup?`<section class="setup dark">${B('title',I('back',15)+' К началу','back')}
      ${label('Первый год · Семейный двор')}
      <h2>Подпись на грамоте</h2>
      <p>Пятьдесят шесть лет спустя после начала Прилива в старом лабиринте нашли новый вход. Только ваша дорога к нему остаётся сухой до зимы.</p>
      <div class="row signatures">
        ${[8,9].map(n=>B('portrait:'+n,face(n,58),a.portrait===n?'chosen':'','Выбрать портрет','aria-label="Портрет '+(n-7)+'"')).join('')}
        <label class="grow">Имя старшины<span class="row"><input class="grow" id="name" type="text" maxlength="24" autocomplete="off" placeholder="Тенрик" value="${esc(a.name)}">${IB('rename','dice','Достать имя из мешка','roll',22)}</span></label>
      </div>
      ${subHeading('Чему вы учились')}
      <div class="choose-path">${(Object.keys(origins) as Origin[]).map(k=>{
        const e=origins[k]
        return B('origin:'+k,`${I(({ink:'map',word:'group',craft:'tools'})[k],21)}<span><b>${e.name}</b> <small>${e.title}</small><span>${e.gift}</span></span>`,k===a.origin?'chosen':'',e.ranks[0])
      }).join('')}</div>
      ${subHeading('Условия гильдии')}
      ${optionsOf((Object.keys(starts) as Mode[]).map(k=>['mode:'+k,starts[k].title,starts[k].note]),'mode:'+a.mode)}
      <p class="terms"><b>План ${starts[a.mode].goal} · В кассе ${starts[a.mode].cash}.</b> ${starts[a.mode].note}</p>
      <label>Имя осени <small>Задаёт перемены в лабиринте и случайности</small><span class="row"><input id="seed" class="grow" type="text" maxlength="32" autocomplete="off" placeholder="Холодная" value="${esc(a.seed)}">${IB('random','dice','Другая осень','roll',22)}</span></label>
      ${B('new','Заложить дом и принять двор '+I('arrow',21),'btn primary large full')}
    </section>`:`<section class="welcome dark">
      ${brands}<h1>Устье</h1><h2><span></span> Право на город <span></span></h2>
      <p>Три месяца, чтобы отстоять семейный дом и получить право заложить город у входа в лабиринт.</p>
      <nav>
      ${slot?B('resume:'+ui.slot,`<span><b>${slot.turns.length===9?'Итоги осени':'Продолжить'}</b><small>${esc(slotText(slot))}</small></span>${I('arrow',22)}`,'btn primary large'):''}
      ${B('school',face(23,40)+'<span><b>Первый месяц старшины</b><small>Обучение с Эрлой · 8 уроков · 35–45 мин</small></span>'+I('arrow',18),'school-start')}
      ${B('setup',slot?I('quill',19)+' Новая игра':'Начать осень '+I('arrow',22),slot?'front-link':'btn primary large')}
      ${B('open:shorts',I('clock',19)+' Короткие партии','front-link')}
      ${B('open:slots',I('book',19)+' Сохранения','front-link')}
      ${B('open:guide',I('help',19)+' Как играть','front-link')}
      </nav>
      ${warnClose()?note('Есть временные записи. Скачайте их в «Сохранениях» перед закрытием вкладки.'):''}
      <div class="front-bottom">Выпуск 03 <span>◆</span> Игровая проба <span>◆</span> 90 дней</div>
      </section>`}
  </main>`
}
const subHeading=(text:string)=>`<h4 class="subfront">${text}</h4>`
export function slotPane(){
  const selecting=ui.startOver||ui.pendingImport!=null
  return modal('Книги старшин',selecting?'Куда записать осень':'Сохранения',
    (ui.storage?'':aside('Браузер закрыл доступ к постоянной записи. Скачайте партию в файл, прежде чем закрыть страницу.','warn','caution'))+
    (selecting?note('Свободное место можно занять сразу. Перед заменой старой партии можно скачать её копию.'):
    note('Распоряжения и итоги записываются сразу. В другом браузере или после переезда файла откройте сохранение из JSON. Запись 02 можно вручную открыть как копию по правилам 03.'))+
    slots.map(id=>{
      const slot=getSlot(id),here=ui.slot===id&&ui.page==='game'
      const state=slot?play(slot):null
      return `<div class="slot row"><b class="slot-id">${id}</b>${slot&&state?`${face(slot.start.portrait)}
        <span class="grow"><b>${esc(slot.start.name)} · ${state.end?(state.end==='won'?'Дом сохранён':'Грамота отозвана'):d10(state.t)}</b>
        ${here?chip('Здесь','ok'):''}${temporary(id)?chip('До закрытия','amber'):''}<small>${words([slot.school&&'Учебная',storyName(slot),subtitle(slot.start)])}</small><small>План ${state.collected} / ${state.quota} · Касса ${state.cash} · Уровень ${state.master.level}</small></span>
        ${IB('download:'+id,'save','Скачать сохранение')}`:`<span class="grow">${slot===false?'Запись недоступна '+B('raw:'+id,'Скачать оригинал','link'):'Свободно'}</span>`}
        ${selecting?B('choose:'+id,slot==null?'Записать':'Заменить','btn soft'):
          slot?B('resume:'+id,'Открыть','btn soft'):ui.page==='game'&&slot==null?B('copy:'+id,'Сделать копию','btn soft'):''}
        </div>`
    }).join('')+
    (!selecting&&ui.page==='game'?note('Копия остаётся в новой ячейке. Дальше игра записывается в прежнюю.'):''),selecting?B('cancel-new','Отмена','btn soft'):
      B('import',I('load')+' Открыть файл','btn soft')+(ui.page==='game'?B('download',I('save')+' Скачать партию','btn primary'):''),'medium')
}
export function overwrite(){
  const old=getSlot(ui.chooseSlot)
  return modal('Ячейка '+ui.chooseSlot,'Заменить эту партию?',
    note(old?esc(slotText(old))+' · '+subtitle(old.start):'Прежняя запись в этой ячейке станет недоступна.')+
    B((old?'download:':'raw:')+ui.chooseSlot,I('save')+' Скачать прежнюю запись','btn soft'),
    B('close','Назад','btn soft')+B('replace','Заменить','btn danger'))
}
export const slotTarget=()=>ui.pendingImport||ui.startOver?emptySlot():0
export function menu(){
  return modal('Ячейка '+ui.slot+' · '+(temporary(ui.slot)?'Временная запись':'Автозапись'),'Устье',
    `<div class="row identity">${face(s.start.portrait,64)}<div><h3>${esc(s.start.name)} · ${s.master.level} ур.</h3>${note(subtitle(s.start))}${note(run.turns.length+' из 9 декад прожито')}</div></div>
    <div class="menu-grid">
    ${B('open:slots',I('book')+' Сохранения','btn soft')}
    ${B('download',I('save')+' Скачать партию','btn soft')}
    ${B('open:guide',I('help')+' Как играть','btn soft')}
    ${B('open:charter',I('scroll')+' Грамота','btn soft')}
    ${B('open:sounds',I(ui.audio?'audio':'mute')+' Музыка и звуки','btn soft')}
    ${B('full',I('window')+' Во весь экран','btn soft')}
    ${B('compact',I('eye')+(ui.compact?' Крупнее текст':' Компактнее текст'),'btn soft')}
    ${B('explain',I('book')+(checking()?' Расчёт до приказа · вкл.':' Расчёт до приказа · выкл.'),'btn soft')}
    ${B('motion',I(ui.motion?'pause':'play')+(ui.motion?' Остановить движение':' Оживить стан'),'btn soft')}
    ${B('open:land',I('town')+' Стан по декадам','btn soft')}
    ${B('setup',I('quill')+' Новая игра','btn soft')}</div>
    ${temporary(ui.slot)?aside('Запись заблокирована. Перед выходом скачайте партию.','warn'):''}`,
    B('title','К началу','link')+B('dismiss','Вернуться в игру','btn primary'))
}
export function charter(){
  const rule=pressure(s),q=mark(s)
  return modal('На десять лет · Первое испытание','Право на город',
    `<div class="letterhead">${logo}<p>«Ставлю двор у брода в залог. Если внесу положенное к последней барке, дорога останется за семьёй. А у входа дадут строить по нашей грамоте».<br><i>${esc(s.start.name)}, старшина</i></p></div>
    ${h('Взнос гильдии',chip(rule.title))}
    <div class="metrics">${['Сентябрь','Октябрь','Ноябрь'].map((m,i)=>{
      const r=s.reports[i*3+2],x=r?r.levy:s.collected
      return metric(m,`${x} / ${rule.marks[i]}${bar(x,rule.marks[i],r&&r.seal==='no'?'danger-bar':'')}`,'С начала осени',r?r.seal==='yes'?'positive':'negative':rule.marks[i]===q?'highlight':'')
    }).join('')}</div>
    <p>С каждой сотни принятого товара 4 монеты идут в план, 6 остаются в кассе. ${small('go:money','Смотреть счета')}.</p>
    ${note('Суммы накопительные. За сентябрь и октябрь дают по 8 монет, если вы в срок. Недостачу разрешено нагнать. За опоздание гильдия теряет 10 доверия, владетель 5.')}
    ${riverLink()}
    ${h('К последней барке')}
    <div class="check-list">${[
      [s.collected>=s.quota,'Взнос от '+s.quota+' монет',s.collected+' / '+s.quota],
      [s.debt===0,'Долг погашен после списания из кассы',String(s.debt)+' мон.'],
      [signed(s).length>0,'Свой или договорной отряд от двух человек',String(signed(s).length)]
    ].map(([ok,text,value])=>split(I(ok?'check':'target',17)+' '+text,'<b>'+value+'</b>',ok?'achieved':'')).join('')}</div>
    ${aside('Грамоту отзовут раньше, если долг выше '+rule.debt+', гильдия три декады подряд покрывает расходы или доверие гильдии либо владетеля опускается до нуля.','warn','caution')}
    ${h('Что останется жителям')}
    ${rightsCard()}
    ${note('Это отдельные результаты осени. Дом можно удержать и без Белой двери.')}`,
    returnBtn()+B('go:contracts','Подряды '+I('arrow'),'btn primary'),'medium')
}
export function guide(){
  const start=ui.page==='game'
  return modal('Короткая памятка','Как прожить первую осень',
    `<p>Вы старшина у нового входа. За девять декад нужно принять достаточно добычи, расплатиться и оставить у себя хотя бы один отряд по договору.</p>
    ${B('open:handbook',I('book',22)+' Справочник старшины · восемь уроков','btn teal full')}
    ${start&&!s.end?B('open:erla',face(23,37)+'<span class="grow"><b>Поговорить с Эрлой</b><small>Совет по вашей партии. Бесплатно и без приказов.</small></span>'+I('chevron',15),'rowbtn erla-link'):''}
    <div class="guide-steps">
    ${[
      ['mail','Примите людей у крыльца','Ответьте, что делать с Миленом. Для личных бесед у вас две встречи на декаду. Значок пера отмечает их цену.','go:letters'],
      ['bag','Раздайте запас','В кладовой есть бесплатная оснастка. Выберите отряд, выдайте вещи и посмотрите, какие из трёх показателей выросли.','go:stock'],
      ['map','Договоритесь о выходе','Сравните «Колесо» и ходы третьего яруса. Выберите цель и темп, закрепите маршрут кнопкой. Вольные работают и без вас.','go:maze'],
      ['clock','Дайте пройти десяти дням','Сверьте сводку и поставьте печать. До неё распоряжения можно отменять. Потом откройте рассказ вернувшихся и проверьте, как изменилась дорога.','review']
    ].map(([ic,title,text,a],i)=>`<div><span>${i+1}</span><div><h4>${title}</h4>${note(text)}</div>${start?IB(a,ic,title,'soft'):I(ic,22)}</div>`).join('')}</div>
    ${more('Касса и план','<p>На весах со 100 монет вам достаётся 6, гильдии 4, владетелю 20, остальное людям. Взнос считают только с принятой добычи. Деньги из кассы его не заменят. Спрос на ближний товар падает. Учитесь ходить дальше или собирайте больше отрядов.</p>')}
    ${more('Личные просьбы и складчина','<p>После первого выхода в «Отрядах» открываются личные просьбы. За встречу можно дать слово, срок до конца следующей декады. В расчёт идёт реальный поход с этим человеком. За верность слову отряд получает преимущество. После нарушения человек откажется работать «До отказа».</p><p>После первой продажи можно договориться с мастером об одном виде общей оснастки. Вещи за личные деньги принадлежат отряду. На замену уходит место в мастерской, пока вы не приостановите заказ.</p>')}
    ${more('Именные вещи','<p>После первого удачного похода на III ярус или глубже загляните в личное дело участника. Мастер со II ступени может изготовить ему одну вещь. Линза помогает с путём, нагрудник с защитой, перевязь с выносом. На самой вещи будет знак одного из знакомых участков. Там она сильнее. До заказа сравните прогнозы для выбранной цели.</p><p>Вещь останется с человеком и после смены отряда. В отчёте о походе можно узнать, что она изменила. Первая тренировка с такой вещью проходит в деле.</p>')}
    ${more('Кому можно отдавать приказы','<p>У своих меняются состав, старший и обучение. Наёмные группы оставляют состав за собой. Вольным можно разово заплатить за подходящую работу или предложить сезонный договор. Вместе идут от 2 до 8 человек. Раненые остаются дома.</p>')}
    ${more('Листы, сдвиги и риск','<p>Сведения стареют. Разведка закрепляет ориентир, но сам ход может сдвинуться. Встречи на пути и в дальней дороге смена условий показаны в расчёте исходов. Груз может пропасть у скупщика и после удачного спуска.</p><p>На V и VI ярус уходят на две декады. На обратной дороге посмотрите, как изменился ход. Один гонец может принести помощь или передать ответ на донесение. Решение о продаже или передаче образца мастеру принимают до возвращения. После потери связи есть одна декада на поиск.</p>')}
    ${more('Как удержать сильных','<p>С ростом уровня меняются запросы. Каждый искатель помнит недостачу и помощь. Нажмите на портрет, чтобы увидеть оставшееся терпение, навыки и условия. Мастеров развивают заказы, здания растут от работы. На II и IV ступенях вы можете определить специализацию.</p>')}
    ${more('Управление и сохранения','<p>1–6 открывают разделы, пробел показывает сводку, Z отменяет распоряжение в этой декаде, Y возвращает его, Esc возвращает назад. Наведите мышь на показатель для пояснения. В меню доступны четыре ячейки и выгрузка партии в файл. Одинаковое имя осени сохраняет последовательность внешних событий.</p>')}`,
    returnBtn()+(start&&!s.end?B('go:letters','К письмам '+I('arrow'),'btn primary'):''),'medium')
}
export function introduction(){
  return modal('Сентябрь · У старого брода','Мы оставляем ключ у тебя',
    `${artOpening()}
    <p>«Сухая дорога одна, сынок. Через наш двор. Если откупщик получит её, где мы станем жить?»</p>
    <p>Вы поставили подпись. Гильдия дала вам ${pressure(s).cash} монет и девяносто дней. Если к последней барке не соберётся ${s.quota} монет взноса, ключи от дома заберут. Уложитесь в срок — и у вас будет первая зима, чтобы строить город.</p>
    ${aside('С каждой сотни принятой добычи 4 идут в план, 6 остаются вам. У крыльца уже ждут трое. Один из них едва стоит.','teal','coin')}`.replace('сынок',s.start.portrait===9?'дочка':'сынок'),
    B('dismiss','Взглянуть на стан','link')+B('replace:erla','Совет матери','btn soft')+B('replace:letter.milen','Выйти на крыльцо '+I('arrow'),'btn primary'),'medium')
}
function artOpening(){
  return '<div class="art intro-art" style="background-image:var(--a-01-dvor)"></div>'
}
