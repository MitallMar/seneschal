// A layer can only combine delivered notes and currently admitted proposals.
function mapLayers(b){
  const paths=b.routes.filter(r=>!r.reason)
  const goals=Object.fromEntries(paths.map(r=>[r.goal,r.goal]))
  const plans=paths.filter(r=>r.goal===ui.goal)
  const guide=[...new Set(plans.flatMap(r=>r.line.map(step=>step.k)))]
  const alerts={}
  if(ui.alerts){
    for(const n of b.records.filter(n=>n.kind==='threat'&&b.rows[n.k])){
      if(!alerts[n.k]||alerts[n.k].at<=n.at)alerts[n.k]=n
    }
    for(const row of Object.values(b.rows)){
      if(row.stop)alerts[row.k]=row.stop
      else if(alerts[row.k]?.state==='quiet')delete alerts[row.k]
    }
  }
  return {goals,plans,guide,alerts}
}
function layerMenu(b){
  if(!ui.layers||ui.lens!=='captain')return ''
  const {goals,plans,alerts}=mapLayers(b)
  const names=Object.values(alerts).map(n=>'<span class="rose">! '+esc(ROUTES[n.k])+'</span> · '+esc(n.reason)+' · '+ago(condition(n,b.t,b.tier).age))
  const tracks=plans.map(p=>p.line.map(n=>ROUTES[n.k]).join(' → ')+' · ≈ '+duration(p.seconds))
  const desc=tracks.length?tracks.join(' / '):Object.keys(goals).length?'К цели подсвечиваются только разрешённые переходы.':'Пока нет допустимых переходов.'
  return '<div class="overlays">'+flow(
    toggle('layer:alternates','Иные замеры',ui.alternates,'line tiny')+
    toggle('layer:alerts','Угрозы',ui.alerts,'line tiny')+
    select('goal',{'':'Без цели',...goals},ui.goal,'Дороги к цели'))+
    '<p class="minor">'+esc(desc)+'</p>'+
    (ui.alerts?'<p class="minor">'+(names.join('<br>')||'Сообщений об угрозах на этих ходах нет.')+'</p>':'')+'</div>'
}
function mapDesk(b){
  const sheet=ui.lens==='personal'?model({lens:'personal',writer:ui.writer}):ui.lens==='eyes'?model({lens:'eyes'}):b
  const head='<div class="topline"><div class="chips">'+toggle('lens:captain','Капитан',ui.lens==='captain')+
    toggle('lens:personal','Личный лист',ui.lens==='personal')+
    toggle('lens:eyes',icon('eye')+' Сейчас',ui.lens==='eyes')+'</div>'+
    (ui.lens==='personal'?peoplePicker(b):flow('<span class="minor">Выход '+b.trip+' · '+stamp(b.t)+'</span>'+
      (ui.lens==='captain'?toggle('layer:layers',ui.layers?'Слои ▴':'Слои ▾',ui.layers,'line tiny'):'')))+'</div>'+layerMenu(b)
  const foot='<div class="paperbar"><span>'+(ui.lens==='personal'?esc(b.people[ui.writer].name)+' · '+esc(b.people[ui.writer].role)+'. Лист может опережать доставку.':
    ui.lens==='eyes'?(b.away?'Взгляд передового не переносит запись к капитану.':'До ближайших изгибов видны только устья.'):
    (mapLayers(b).plans.length?'Золотом показаны пути к цели «'+esc(ui.goal)+'». ':'Ходов на листе · '+Object.keys(b.rows).length+'. ')+(ui.alerts?'Знак ! отмечает опасный участок по докладу.':'Выберите линию для сверки.'))+'</span>'+
    linkBtn('tab:archive','Версии '+icon('arrow'))+'</div>'
  const left=chart(sheet,ui.lens,ui.k,head,foot)+summary(b)
  if(b.away)return columns(left,patrolPanel(b))
  if(b.lost)return columns(left,lostPanel(b))
  if(b.run)return columns(left,pausedPanel(b))
  const can=b.sight.mouths.includes(ui.k)
  const here='<div class="eyebrow">Отряд у метки</div><h2>'+esc(b.sight.place.name)+'</h2><p>'+esc(b.sight.place.mark)+' · '+(b.sight.place.stable?'неизменное место':'сверяйте приметы')+'</p>'
  const row=sheet.rows[ui.k]
  const inspect=ui.lens==='eyes'?'<p>Устья видны с текущего места. За изгибом нужен отдельный осмотр.</p>':
    stampSheet(sheet)+(row?linkBtn('tab:review','Разобрать записи · '+row.list.length+' '+icon('arrow')):'')
  const actions=can?stack(primary('tab:scout',icon('nav')+' Поручить разведку')+
    line('walk:'+ui.k,'Пройти вручную · '+ROUTES[ui.k],b.coins<1)):
    line('tab:review','Открыть свидетельства')
  return columns(left,here+block(mouthsHere(b))+block(inspect)+block(actions)+
    '<div class="row block">'+(b.canRetreat?linkBtn('retreat','Отступить на шаг'):linkBtn('tab:archive','Новый выход'))+linkBtn('tab:passage','Переход '+icon('arrow'))+'</div>')
}
function lostPanel(b){
  return '<div class="eyebrow">Ориентация потеряна</div><h2>Где отряд?</h2><p>На листе написано «'+esc(b.sight.place.name)+'». До проверки позиции нельзя поручить переход.</p>'+
    block(hint('На стене виден знак «'+esc(b.sight.place.mark)+'».'))+
    block(stack(primary('locate:match','Сверить по меткам · 45 с',!b.canMatch)+line('locate:survey','Повторить осмотр · 240 с, 2 мед.',b.coins<2)+
      line('tab:review','Сравнить показания')))
}
function peoplePicker(b){
  return select('writer',Object.fromEntries(b.people.map((p,i)=>[i,p.name+' · '+p.role])),ui.writer,'Участник')
}
function crewDesk(b){
  const avatars=b.people.map((p,i)=>{
    const sheet=model({lens:'personal',writer:i}),roads=sheet.records.filter(n=>n.kind==='road').length
    const points=new Set(sheet.records.filter(n=>n.kind==='place').map(n=>n.mark)).size
    return toggle('writer:'+i,'<span class="row"><b>'+p.name+'</b><small>'+p.role+'</small></span>'+
      canvasTag(sheet,'personal','',true)+'<span class="row"><small>Отрезков '+roads+'</small><small>Мест '+points+'</small></span>',ui.writer===i,'portrait')
  })
  const chosen=b.people[ui.writer]
  const detail='<div class="eyebrow">Личный лист</div><h2>'+chosen.name+'</h2><p>'+chosen.role+' · занятость '+chosen.busy+'%</p>'+
    (ui.writer===2&&b.conditions.ward?'<div class="mt">'+hint('Лада держит оберег. Отмечает устойчивые места, где можно передохнуть.')+'</div>':'')+
    block(grid(['Навык','Обычно','Сейчас'],SKILLS.map((label,j)=>[label,chosen.base[j],'<span class="green">'+chosen.current[j]+'</span>']),'compact'))+
    block(stack(primary('personal','Развернуть лист')+line('audit','Сравнить восемь условий')))
  const settings=section(bar('Влияние на следующие записи','Условия похода')+
    flow(Object.entries(PRESSURES).map(([k,t])=>toggle('pressure:'+k,t,b.conditions[k])).join(''))+
    '<p class="minor mt">Изменения действуют с нового шага. Пройденное не пересчитывается. Для равного сравнения есть контрольный круг.</p>')
  return columns(bar('Шесть участников · выход '+b.trip,'Личные карты',line('tab:chart','На схему'))+
    '<div class="third">'+avatars.join('')+'</div>'+settings,detail+
    block('<h3>Смена проводника</h3>'+(b.replaced?'<p>Вместо Тихона идёт Яра. '+(b.losses.at(-1).how==='share'?'Перед уходом сверили записей · '+b.losses.at(-1).saved+'.':'Содержание оставшихся у проводника записей неизвестно.')+'</p>':
      '<p class="minor mb">Листы у капитана останутся. Испытайте на возвращении без доклада.</p>'+line('guideMenu','Выбрать способ передачи',!!(b.away||b.run)))))
}
const exerciseHints={
 bearing:'Сравните азимут и зарисовки одного хода. Можно выбрать другой замер или отправить на сверку.',
 length:'Сопоставьте шаги спутников при совпадающих метках. Чья оценка выпадает из ряда?',
 miss:'На обратном шаге у проводника нет новой линии. Проверьте записи остальных в это же время.',
 merge:'У одинаковых названий разные приметы. Сопоставьте название со знаком.',
 duplicate:'Один знак встречается под разными именами. Сверьте, действительно ли это новый зал.',
 loop:'Проводник узнал начало пути. Сравните метку настоящего кострища с концом его записи.',
 position:'Сверьте стену с листами, восстановите положение и исправьте подпись.',
 lost:'Отступление сбило направление. Сначала найдите свою позицию, потом выберите замер обратного хода.'
}
function auditCrew(b){
  const rows=audition(game)
  const table=grid(['Условие',...ROLES.map(r=>r[0])],rows.map(r=>[r.title,...r.crew.map(c=>'<b>'+c.count+'/6</b><p>'+(c.metres===null?'Точки · '+c.places:c.metres+' м')+'</p>')]))
  popup('Один маршрут, шесть листов','<p>Контрольная группа с Тихоном, карта «'+esc(MAPS[b.map])+'», зерно '+b.seed+'. Для каждой строки повторены шесть отрезков при одном изменённом условии. Указаны число записей и средняя абсолютная ошибка длины. Для пустого маршрута показано число отметок.</p>'+table+
    '<p>Здесь проверяется способность вести лист. Ошибку длины знает испытатель. Капитан видит только показания.</p>',true)
}
function reviewDesk(b){
  const k=ui.k,row=b.rows[k]
  const tabs=flow(Object.keys(b.rows).map(key=>toggle('k:'+key,ROUTES[key],k===key)).join(''))
  const top=bar('Листы отряда и сообщения','Сверка источников',line('exercises','Испытать ошибку'))+tabs
  const ref=anchors(b.records)
  const marks=section('<h3>Опорные метки</h3>'+grid(['По записям','Отличительный знак'],Object.entries(ref).map(([mark,name])=>[esc(name),esc(mark)]),'compact'))
  if(!row)return columns(top+empty('Выберите ход с записью или пройдите его вручную.')+marks,line('tab:chart','К схеме'))
  const locked=!!(b.run||b.away)
  const render=n=>{
    const chosen=n.id===row.chosen.id
    const issues=anomalies(n,ref)
    const buttons='<p class="minor">Основание · '+esc(n.root)+'</p>'+
      (issues.length?'<p class="gold">'+esc(issues.join('. '))+'</p>':'')+
      flow(smallBtn('decide:trust:'+n.id,chosen&&row.decision.mode==='trust'?'✓ Принято':'Принять',locked)+
        (issues.length?smallBtn('decide:correct:'+n.id,'Исправить по знаку',locked):''))
    return paper(n,{picked:chosen,buttons})
  }
  const list=[...row.list].sort((a,b)=>b.at-a.at||a.source.localeCompare(b.source,'ru'))
  function sideList(records){
    return records.length?'<div class="scroll">'+records.map(render).join('')+'</div>':empty('Источников пока нет')
  }
  const exercise=b.exercise&&k==='west'?hint('Контрольный отход. '+exerciseHints[b.exercise]):''
  const ledger=section('<div class="half start"><div><h3 class="green">В отряде</h3>'+sideList(list.filter(n=>!n.foreign))+'</div>'+
    '<div><h3 class="violet">Со стороны</h3>'+sideList(list.filter(n=>n.foreign))+
    (row.repeated?'<p class="mt gold">Повторных пересказов · '+row.repeated+'. Уточните общее происхождение.</p>':'')+
    '<div class="block"><h3>Сверенные знаки</h3>'+grid(['Знак','Место'],Object.entries(ref).map(([mark,name])=>[esc(mark),esc(name)]),'compact')+'</div></div></div>')
  const actions='<div class="eyebrow">Решение капитана</div><h2>'+ROUTES[k]+'</h2>'+
    flow(statusOf(row)+chip('Оснований · '+row.independent)+chip('Листов · '+row.list.length))+
    block(paper(row.chosen,{picked:true,compact:true}))+
    '<p class="minor mt">'+decisionNames[row.decision.mode]+'</p>'+
    (row.reasons.length?block('<p class="gold">'+row.reasons.map(esc).join(' · ')+'</p>'):'')+
    block(stack(primary('decide:expert:'+row.chosen.id,'Картограф · 6 мед., 600 с',locked||b.coins<6)+
      line('decide:doubt','Оставить под вопросом',locked)+line('decide:auto','Сводка заново',locked)))+
    block(field('Навык картографа отряда',select('cart',{30:'Начинающий · 30',72:'Опытный · 72',95:'Мастер · 95'},b.cart))+
      '<p class="minor">Опыт помогает заметить меньший разброс. Без своих меток даже мастер не подтвердит чужой лист.</p>')+
    block(flow(linkBtn('tab:chart','К схеме')+linkBtn('logs','Решения')))
  return columns(top+exercise+ledger+chart(b,'captain',k),actions)
}
function archiveDesk(b){
  const v=ui.version,selected=v>=0?model({version:v}):b
  const versions=Object.fromEntries([['-1','Сейчас · '+b.trip],...b.versions.map((q,i)=>[i,'Выход '+q.trip+' · '+stamp(q.at)])])
  const header='<div class="topline"><div class="where">Схема капитана</div>'+select('version',versions,v,'Версия')+'</div>'
  const records=Object.values(selected.rows)
  const choices=section('<h3>Принятые основания</h3>'+(records.length?grid(['Ход','Источник','Осмотр','Выбор'],records.map(r=>[ROUTES[r.k],esc(r.chosen.source),stamp(r.chosen.at),decisionNames[r.decision.mode]])):empty('В этом выходе ещё нет дорог.')))
  const gates=[...new Map(selected.records.filter(n=>n.gate).map(n=>[n.trip,n])).values()]
  const landing=gates.length?section('<h3>Положение первой ступени</h3>'+grid(['Выход','Переход','До ступени','Метка'],gates.map(n=>[n.trip,'Спуск '+esc(n.gate.number),n.gate.offset+' м',esc(n.mark)]))+
    '<p class="minor mt">Номер связывает записи даже при сдвиге ступени на площадке. Расстояние отсчитывают от одной скобы. Это контрольный пример замера.</p>'):''
  const panels=chart({...selected,archiveTrip:v<0?b.trip:b.versions[v].trip},'archive',ui.k,header)+choices+landing
  const side='<div class="eyebrow">История схемы</div><h2>'+stamp(selected.seenAt).split(' · ')[0]+' год</h2>'+
    numberRow([['Уцелело',selected.records.length],['Выходов',b.trip],['Выцвело',b.faded]])+
    '<p class="minor">Давность считают от наблюдения. Когда бумага уцелела, а ход обвалился, лежащая в архиве линия остаётся прежней.</p>'+
    (v>=0?block(stack(primary('restore:'+v,'Восстановить решения',!!(b.run||b.away))+line('current','Текущая версия'))):'')+
    block('<h3>Следующий выход</h3><p class="minor mb">Вернувшись к старту, закрепите листы перед подъёмом. При передаче в архив сохраняются наблюдения и решения.</p>'+
      field('Когда снова спуститься',select('days',{1:'Завтра',30:'Через месяц',365:'Через год',3650:'Через десять лет'},ui.days||30))+
      field('Чем закрепить записи',select('ink',Object.fromEntries(Object.entries(INKS).map(([k,v])=>[k,v[0]+' · '+v[1]+' мед.'])),ui.ink||'ink'))+
      primary('depart','Закрыть выход и вернуться',!b.canDepart||b.coins<INKS[ui.ink||'ink'][1])+
      (!b.canDepart?'<p class="minor mt">Сначала вернитесь к первой метке или откройте готовый опыт.</p>':''))+
    block(stack(line('age','Сравнить глубины и чернила')+line('old','Открыть десятилетний лист')))
  return columns(panels,side)
}
function ageTable(){
  const examples=inkTrials()
  const age=grid(['Ярус','Дороги сразу','Через месяц','Через 10 лет','Угрозы через месяц','Места / приметы через 10 лет'],examples.map(t=>{
    const [a,b,c]=t.dated
    return [t.title,a.roads,b.roads,c.roads,b.threats,c.places+' / '+c.patterns]
  }))
  const ink=grid(['Ярус','Снято','Уголь','Чернила · 4 мед.','Фиксация · 12 мед.'],examples.map(t=>[t.title,t.initial,...t.media.map(m=>m.saved+' / '+m.fresh)]))
  popup('Возраст и сохранность','<p>Один маршрут по Аметистовому берегу. Сравнение материалов на каждом ярусе начинается с одинаковых записей. У предела Лада узнаёт только метку спуска.</p>'+
    '<h3>Сколько записей актуально, если лист уцелел</h3>'+age+
    '<h3>После подъёма и десяти лет</h3><p>В каждой ячейке указано, сколько записей читается и сколько из них ещё пригодно по возрасту.</p>'+ink+
    '<p>Неизменное место служит опорой и через десятилетие. Свежесть дороги и безопасность стоянки оцениваются отдельно. Пороги и порча бумаги — параметры опыта.</p>',true)
}
function patrolPanel(b){
  const a=b.away
  const phase={normal:a.radio?'Связь есть':'Связи нет',late:'Задержались',missing:'Не вышли на связь'}[a.phase]
  const eyes=ui.lens==='eyes'
  const sight=eyes?model({lens:'eyes'}).away.eyes:[]
  return '<div class="eyebrow">Отряд разделён</div><h2>'+a.team.join(' и ')+'</h2>'+
    '<p>'+JOBS[a.job][0]+' · '+ROUTES[a.k]+'</p>'+
    block(flow(chip(phase,a.radio&&a.phase==='normal'?'green':'rose')+chip(a.sent?'Копия принята':'Доклада пока нет','gold')))+
    block((eyes?sight.map(n=>'<p class="green">'+ROUTES[n.k]+' · '+labels[n.state]+' · '+n.metres+' м</p>').join(''):'')+
      '<p class="minor mt">Переключение взгляда не переносит листы.</p>'+
      flow(linkBtn('lens:eyes',icon('eye')+' Впереди')+linkBtn('lens:captain','У капитана')+linkBtn('patrolSheet','Лист проводника')))+
    block(stack(
      (a.phase!=='missing'?line('team:radio',a.radio?'Прервать связь':'Вернуть связь'):'')+
      (a.phase==='late'?primary('team:wait','Подождать · 180 с'):'')+
      (a.phase==='missing'?primary('team:search','Искать своих · 540 с, 6 мед.',b.coins<6):'')+
      (a.phase==='normal'?
        (a.sent?'':line('team:report','Передать доклад',!a.radio))+
        primary('team:return','Собраться и сверить · '+a.waiting+' с')+
        (!a.sent?line('team:silent','Вернуться без передачи'):''):'')))+
    block('<p class="minor">На поручение выделено '+a.cost.seconds+' с. Ожидание и поиск оплачиваются отдельно.</p>')
}
function scoutDesk(b){
  if(b.lost)return columns(summary(b),lostPanel(b))
  if(b.run)return columns(summary(b),pausedPanel(b))
  if(b.away){
    const sheet=ui.lens==='eyes'?model({lens:'eyes'}):ui.lens==='personal'?model({lens:'personal',writer:0}):b
    return columns(chart(sheet,ui.lens,b.away.k,'<div class="topline"><span class="where">'+
      (ui.lens==='eyes'?'Глазами передового':ui.lens==='personal'?'Личный лист':'Карта капитана')+'</span>'+chip(b.away.sent?'Доклад получен':'Ждём доклада')+'</div>')+summary(b),patrolPanel(b))
  }
  const jobs=b.jobs.map(j=>toggle('job:'+j.k,'<span class="row"><b>'+j.name+'</b><span class="minor">'+(ui.pair?j.pair:j.solo).seconds+' с</span></span><small>'+j.desc+'</small>',ui.job===j.k,'job'))
  const selected=b.jobs.find(j=>j.k===ui.job),cost=ui.pair?selected.pair:selected.solo
  const otherEntrances=b.sight.mouths.filter(k=>k!==ui.k)
  const alternative=ui.job==='bypass'?otherEntrances.length?
    field('Какое ещё устье проверить',select('alternate',Object.fromEntries(otherEntrances.map(k=>[k,ROUTES[k]])),otherEntrances.includes(ui.alternate)?ui.alternate:otherEntrances.at(-1))):
    hint('У метки не видно другого устья.'):''
  const controls='<div class="eyebrow">Поручение</div><h2>'+selected.name+'</h2><p>'+selected.desc+'</p>'+
    block(field('Устье у метки «'+b.sight.place.name+'»',optionsAt(b))+alternative+field('Кого отправить',select('pair',{0:b.people[0].name+' · один',1:b.people[0].name+' и Рута · пара'},Number(ui.pair)))+
    field('Связь',select('radio',{1:'Можно передать доклад',0:'Передача только при встрече'},Number(ui.radio)))+
    field('Условия испытания',select('problem',{normal:'По графику',risk:'По риску',late:'Задержка',missing:'Нет ответа'},ui.problem)))+
    block(numberRow([['Срок',duration(cost.seconds)],['Расход',money(cost.coins)],['Риск',cost.risk+'%']])+
      '<p class="minor mb">Риск задержки или пропажи действует в режиме «По риску». Пара приносит второе наблюдение, но оба идут вместе.</p>'+
      primary('send',icon('nav')+' Отправить',ui.job==='bypass'&&!otherEntrances.length||b.coins<cost.coins+(ui.problem==='risk'||ui.problem==='missing'?6:0)))
  return columns(bar('Восемь поручений','Что нужно выяснить')+'<div class="half">'+jobs.join('')+'</div>'+summary(b),controls)
}
