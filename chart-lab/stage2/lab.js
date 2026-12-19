// Public entry points for the controller. State mutations are atomic: a failed
// command, including an unaffordable purchase, must leave the journal intact.
const SAMPLES={blank:'Чистый лист',fork:'У развилки',mistake:'Спор о залах',campaign:'После сдвига',trade:'Перекупщики',old:'Десять лет спустя',dara:'Просьба Дары'}
function newLab(options={}){
  const scenario=options.scenario||'fork'
  need(SAMPLES[scenario])
  const s=setup({...options,epoch:['old','campaign'].includes(scenario)?0:1})
  if(['campaign','old'].includes(scenario)){
    for(const k of ['inner','neck','west','east','neck','inner'])walk(s,k)
    depart(s,scenario==='old'?3650:1,'spell')
  }
  if(['fork','mistake'].includes(scenario)){
    walk(s,'inner')
    if(scenario==='mistake')s.fault='merge'
    walk(s,'neck')
  }
  if(scenario==='trade')for(const seller of ['office','scribe','trader','broker'])buy(s,seller)
  if(scenario==='dara')s.dara=startDara(options.event||REQUEST,options.window||25200)
  return s
}
function command(prev,action,...args){
  const s=copy(prev)
  const [a,b]=args
  switch(action){
    case 'walk':walk(s,a);break
    case 'retreat':walk(s,need(s.retreat.at(-1)));break
    case 'locate':locate(s,a);break
    case 'pressure':pressure(s,a);break
    case 'fault':free(s);need(MISTAKES[a]);s.fault=a;break
    case 'cart':free(s);need([30,72,95].includes(a));s.cart=a;break
    case 'guide':changeGuide(s,a);break
    case 'decide':free(s);decide(s,...args);break
    case 'restore':free(s);restoreEdition(s,a);break
    case 'depart':depart(s,a,b);break
    case 'send':sendTeam(s,...args);break
    case 'team':teamAction(s,a);break
    case 'buy':buy(s,a,b);break
    case 'verify':verifyStamp(s,a);break
    case 'sell':consign(s,...args);break
    case 'policy':free(s);need(POLICIES[a]);s.policy=a;break
    case 'load':free(s);need([0,16000,32000].includes(a));s.cargo=a;s.wounded=!!b;break
    case 'start':startRoute(s,a);break
    case 'resume':resume(s,a);break
    case 'dara':daraStep(s,...args);break
    case 'request':s.dara=startDara(a||REQUEST,b||25200);break
    default:throw Error('Неизвестный приказ')
  }
  return s
}
const serialize=s=>JSON.stringify(s)
function reopen(text){
  const s=JSON.parse(text)
  need(s.schema==='charts/2'&&Array.isArray(s.book)&&Object.hasOwn(MAPS,s.map)&&Object.hasOwn(TIERS,s.tier),'Неизвестный формат')
  need(s.book.every(n=>n.id&&Number.isFinite(n.at)&&n.received>=n.at),'Повреждены сроки записей')
  return s
}
function publicView(s,options={}){
  const {lens='captain',writer=0,version=-1,buyer='Обоз'}=options
  const local=surroundings(s,s.pos)
  const sight=s.lost?{place:{name:s.marker,mark:local.place.mark},mouths:[]}:local
  let records=usable(s),rows=collate(s),picks=s.picks
  const people=CREW.map(i=>ability(s,i))
  const a=s.away
  const viewed=version>=0?edition(s,version):null
  if(viewed){records=viewed.records;rows=viewed.rows;picks=s.versions[version].picks}
  if(lens==='personal'){
    records=s.sheets[people[writer].name].filter(n=>!s.faded[n.id]&&(viewed?n.at<=viewed.at:true))
    rows=collate({...s,picks:{}},records);picks={}
  }
  const client=need(CLIENTS.includes(buyer))&&buyer
  const quotes=usable(s).filter(n=>['road','ore','pattern','threat'].includes(n.kind)).map(n=>({n,...quote(s,n,client)}))
  return copy({
    map:s.map,seed:s.seed,t:s.t,tier:s.tier,trip:s.trip,coins:s.coins,
    ink:s.ink,conditions:s.conditions,cart:s.cart,fault:s.fault,lost:s.lost,canRetreat:!!s.retreat.length,
    canDepart:!s.lost&&s.pos===0&&!a&&!s.run,canMatch:s.lost&&!!anchors(usable(s))[local.place.mark],
    people,records,rows,picks,decisions:viewed?viewed.decisions:s.decisions,seenAt:viewed?.at||s.t,
    versions:s.versions.map(v=>({trip:v.trip,at:v.at,count:v.ids.length})),losses:s.losses,replaced:s.replaced,
    faded:Object.keys(s.faded).length,events:s.events,sight,
    away:a?{job:a.job,k:a.k,team:a.team,start:a.start,cost:a.cost,radio:a.radio,phase:a.phase,sent:a.sent,waiting:a.waiting,
      eyes:lens==='eyes'?a.eyes:null}:null,
    jobs:Object.entries(JOBS).map(([k,[name,,desc]])=>({k,name,desc,solo:taskCost(s,k,false),pair:taskCost(s,k,true)})),
    offers:auditMarket(s),sales:s.sales,quotes,bought:s.bought,trust:s.trust,checks:s.orders,secrecy:valueOfSecrecy(s),
    routes:s.lost?[]:routes(s),policy:s.policy,cargo:s.cargo,wounded:s.wounded,run:s.run,receipts:s.receipts,
    dara:daraPublic(s.dara,lens==='eyes')
  })
}
