// Append-only observations. Personal and third-party papers are never read
// directly by the planner. A receipt and a decision each have their own time.
function campaign(fixture, seed, tape=[]) {
  if(![0,1,2].includes(seed)) throw Error('world')
  const host=referee(fixture,seed), m=host.initial()
  const notes=[], delivery=[], choices=[], external=[], actions=[], shared=[]
  let trip=1, t=7*3600, guide='Тихон', away=null, radio=true, intent=null
  const days=[0,1,12,19], at=()=>({trip,t,day:days[trip]})
  function put(author,k,state,reason,data={},foreign=false) {
    const n={id:'charts-'+(notes.length+external.length+1),author,k,state,reason,...at(),...data,foreign}
    ;(foreign?external:notes).push(n)
    return n
  }
  function mark(k,id) { choices.push({k,id,...at()}) }
  function deliver(n,how,accept=true) {
    delivery.push({...n,received:at(),how})
    if(accept) mark(n.k,n.id)
  }
  function pair(n,how='Сверка записей') { deliver(n,how); return n }
  const clock=(h,min)=>{t=3600*h+min*60}
  pair(put('Лада','camp','place','Оберег выровнялся. Отметила лишь стоянку.',{p:m.camp.p}))
  clock(7,4)
  pair(put(guide,'camp','place','Обошёл край зала у провала.',m.camp))
  clock(7,6)
  pair(put(guide,'guard','safe','На стоянке было тихо.'))
  clock(7,10)
  pair(put(guide,'home','crossed','Засёк путь от кострища до слияния.',{...m.home,metres:116}))
  clock(7,12)
  pair(put(guide,'neck','crossed','Идёт одним рукавом до зарубки.',{...m.neck,metres:73}))
  clock(7,18)
  pair(put(guide,'west','crossed','Прошёл к воде. Боковых ходов не отметил.',{...m.west,metres:156}))
  clock(7,21)
  pair(put(guide,'lake','place','Нанёс берег и отметку жилы.',m.lake))
  clock(7,23)
  pair(put(guide,'vein','ore','У воды мерцали кристаллы. Запас не мерил.'))
  trip=2
  clock(9,8)
  pair(put(guide,'east','dead','Заглянул с развилки. За плитой словно стена.',m.east))
  clock(9,10)
  deliver(put('Капитан','east','doubt','Слышно эхо. Возможно, ход уходит за плиту.',{line:[m.here.p,[163,128],[170,125],[177,124],[180,126]]}),'Личная пометка',false)
  trip=3
  clock(8,28)
  pair(put('Лада','camp','place','Узнала место по оберегу. В пути держала защиту.',{p:m.camp.p}))
  clock(8,36)
  pair(put(guide,'home','crossed','Сверил шаги до слияния.',{...m.home,metres:116}))
  clock(8,39)
  pair(put(guide,'neck','crossed','Прошли до зарубки вместе.',{...m.neck,metres:73}))
  clock(8,40)
  const start=t
  const book=v=>delivery.filter(n=>n.received.trip<=v)
  const selected=v=>Object.fromEntries(choices.filter(c=>c.trip<=v).map(c=>[c.k,c.id]))
  function report(how) {
    if(!away.sent) {
      deliver(away.n,how)
      away.sent=true
    }
  }
  function act(a) {
    if(typeof a!=='string'||a.length>80||intent) throw Error('invalid action')
    const [verb,k,id]=a.split('/')
    const branch=k==='east'||k==='west'
    function require(ok){ if(!ok) throw Error('unavailable '+a) }
    const plan=advice(publicBook(3))
    switch(verb) {
      case 'buy': {
        require(!external.some(n=>n.how==='Покупка'))
        // Sketch is a source's assertion. No sampling of the new world here.
        const n=put('Артель «Соль»','east','sketch','Обогнули плиту с востока. До жилы около 210 м по шагам.',
          {trip:null,day:17,t:16*3600+5*60,how:'Покупка',metres:210,
           line:[m.here.p,[168,127],[183,122],[191,132],[184,142],m.lake.p]},true)
        deliver(n,'Покупка · 4 медяка',false)
        break
      }
      case 'meet': {
        require(!external.some(n=>n.how==='Обмен'))
        const own=plan.neck
        // The visitor receives only this measurement. Do not copy cells,
        // personal papers, candidate routes or other records into the trade.
        shared.push({to:'Мирон',k:own.k,metres:own.metres,line:own.line,observed:own.day,...at()})
        const n=put('Мирон','west','warning','Слышал обвал за западным поворотом. Камней не видел.',
          {trip:null,t:start-300,how:'Обмен'},true)
        deliver(n,'За схему общего хода',false)
        deliver(put('Мирон','guard','tracks','Видел следы у кострища. В зал не входил.',
          {trip:null,t:start-1200,how:'Обмен'},true),'За схему общего хода',false)
        break
      }
      case 'replace':
        require(!away && guide==='Тихон')
        guide='Яра'
        deliver(put(guide,'east','doubt','По звуку воды предполагаю поворот к востоку.',{line:[m.here.p,[164,130],[170,129]]}),'При смене',false)
        break
      case 'choose': {
        require(branch&&(id==='none'||delivery.some(n=>n.k===k&&n.id===id)))
        mark(k,id)
        break
      }
      case 'send':
      case 'deep': {
        require(!away&&branch)
        const full=verb==='deep'
        if(full) require(plan[k].bend)
        else require(!plan[k].seen)
        const span=(full?plan.far:plan.near)/2
        require(plan.reserve>=plan.home+2*span)
        t+=span
        const {vision,result,record}=host.survey(k,full)
        const reason={
          bend:'Обогнул плиту. Ход продолжается, берег не виден.',
          blocked:'Вижу завал поперёк хода. Дальше не прошёл.',
          crossed:'Дошёл до отметки у воды. Сверил длину по шагам.'
        }[result]
        const n=put(guide,k,result,reason,record)
        away={n,vision,span,full,k,sent:false}
        break
      }
      case 'link':
        require(away)
        radio=!radio
        break
      case 'signal':
        require(away&&radio&&!away.sent)
        report('По связи')
        break
      case 'back':
        require(away)
        t+=away.span
        report('При встрече')
        away=null
        radio=true
        break
      case 'order':
        require(!away && (k==='home'||(branch&&plan[k].ready)))
        intent={k,...at(),seconds:k==='home'?plan.home:plan[k].seconds,margin:k==='home'?plan.reserve-plan.home:plan[k].margin}
        break
      case 'wait':
        require(!away&&plan.reserve>=plan.home+120)
        t+=120
        break
      default: throw Error('unknown action')
    }
    actions.push(a)
  }
  function publicBook(v) {
    return {trip:v,who:v===3?guide:'Тихон',shared:shared.filter(n=>n.trip<=v),records:book(v),picks:selected(v),decisions:choices.filter(c=>c.trip<=v),
      elapsed:v===3?t-start:0,back:v===3&&away?away.span:0}
  }
  // The returned view contains only information available in that perspective.
  function view(v=3,lens='book') {
    const b=publicBook(v)
    const active=v===3, who=active?guide:'Тихон'
    const contact=active&&away?{k:away.k,radio,sent:away.sent,span:away.span,full:away.full}:null
    const base={...b,who,contact,lens,intent:active?intent:null,
      time:active?at():b.records.at(-1).received}
    if(lens==='book') return structuredClone(base)
    let records=[],vision=null
    if(lens==='guide'||lens==='mage') records=notes.filter(n=>n.trip<=v&&n.author===(lens==='mage'?'Лада':who))
    if(lens==='outside') records=external.filter(n=>b.records.some(d=>d.id===n.id)).map(n=>b.records.find(d=>d.id===n.id))
    if(lens==='eyes'&&active) vision=away?away.vision:m.here
    if(lens==='rear'&&active) vision=m.here
    return structuredClone({...base,shared:[],records,picks:{},decisions:[],vision})
  }
  if(!Array.isArray(tape)) throw Error('bad log')
  for(const a of tape) act(a)
  return {act,view,save:()=>JSON.stringify({format:'charts/1',seed,tape:actions})}
}

function reopen(fixture,json) {
  const d=JSON.parse(json)
  if(d.format!=='charts/1'||!Array.isArray(d.tape)) throw Error('bad version')
  return campaign(fixture,d.seed,d.tape)
}

// Pure proposal, independent of geometry, radio-inaccessible records and referee.
function advice(b) {
  const reserve=1180-b.elapsed-b.back
  const delay=b.who==='Яра'?40:0
  const near=80+delay, far=320+delay
  const picked=k=>b.records.find(n=>n.k===k&&n.id===b.picks[k])
  const home=(picked('home')?.metres||0)+(picked('neck')?.metres||0)
  function branch(k) {
    const rows=b.records.filter(n=>n.k===k), pick=picked(k)
    const seen=rows.filter(n=>!n.foreign&&n.trip===b.trip&&['blocked','bend','crossed'].includes(n.state)).at(-1)
    const blocked=seen?.state==='blocked'
    const bend=seen?.state==='bend'
    const readyByMap=!!(b.trip===3&&seen?.state==='crossed'&&pick?.id===seen.id)
    const proof=!!seen
    const guess=!!(pick?.metres&&!blocked)
    const seconds=guess?2*pick.metres+120+home:null
    const margin=guess?reserve-seconds:null
    const status=blocked?'Завал':readyByMap?'Проверен':bend?'До поворота':!pick?'Под вопросом':
       ({dead:'Тупик?',sketch:'Со слов',crossed:'Старый путь',warning:'Риск обвала',doubt:'Догадка'}[pick.state]||'Под вопросом')
    const ready=readyByMap&&margin>=0
    const conflict=!proof && new Set(rows.map(n=>n.state)).size>1
    const cost=bend?far:near, enough=reserve>=cost+home
    const hint=!enough&&!blocked&&!readyByMap?'На новую проверку не хватает времени с учётом возврата.':blocked?'Проход перекрыт. Проверьте другой ход или вернитесь.':
      ready?'До берега дошли. Запас времени позволяет осмотреть жилу.':
      readyByMap?'До берега дошли, но на работу и обратный путь времени мало.':
      bend?'Тупика здесь нет. Чтобы узнать путь до воды, нужна дальняя проверка.':
      seen?'Выберите свежий доклад в записях, чтобы принять путь.':
      conflict?'Свидетельства расходятся. Разведчик может заглянуть за поворот.':
      !rows.length?'В этом походе ответвление не отмечено.':
      'Сегодня здесь ещё не проходили. Сначала проверьте поворот.'
    return {k,enough,rows,pick,seen,blocked,bend,readyByMap,seconds,margin,status,ready,conflict,hint}
  }
  return {home,reserve,near,far,neck:picked('neck'),west:branch('west'),east:branch('east')}
}
