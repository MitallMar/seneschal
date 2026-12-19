// Named reference cohorts are separate from the player's hidden world.
function inkTrials(){
  return Object.entries(TIERS).map(([tier,o])=>{
    const s=setup({tier,epoch:0,seed:3417})
    for(const k of ['inner','neck','west','east','neck','inner'])walk(s,k)
    fact(s,'Рута','threat','guard','У входа слышен скрежет.')
    const records=usable(s), initial=records.length
    const dated=[0,30,3650].map(days=>{
      const live=records.filter(n=>condition(n,s.t+days*DAY,tier).fresh)
      const count=kind=>live.filter(n=>n.kind===kind).length
      return {days,roads:count('road'),threats:count('threat'),places:count('place'),patterns:count('pattern')}
    })
    const media=Object.entries(INKS).map(([key,[name,cost]])=>{
      const a=copy(s)
      depart(a,3650,key)
      const archived=edition(a,0)
      return {key,name,cost,saved:archived.records.length,fresh:archived.records.filter(n=>condition(n,a.t,tier).fresh).length}
    })
    return {tier,title:o.title,initial,dated,media}
  })
}
function tradeTrials(){
  const examples=[]
  for(const world of ['B','A']){
    for(const strategy of ['own','skipper','broker','verified']){
      const s=newLab({world,scenario:'fork',seed:3417})
      const start=s.t,cash=s.coins
      if(strategy==='own'){
        sendTeam(s,'mark','west',false,true)
        teamAction(s,'return')
      }else{
        buy(s,strategy==='verified'?'broker':strategy)
        if(strategy==='verified')verifyStamp(s,collate(s).west.chosen.id)
      }
      s.policy='market'
      const proposal=routes(s).find(q=>q.id==='west'&&!q.reason)
      const planned=proposal?.seconds??null
      if(proposal)startRoute(s,proposal.id)
      const arrived=s.pos===3
      const seconds=s.t-start,coins=cash-s.coins
      const result=s.run?.paused==='blocked'?'Пришли к завалу всей группой':
        s.run?.paused==='distance'?'Ошибка длины, требуется решение':
        arrived?'Достигли берега':strategy==='verified'?'Подлог обнаружен':'Проверили без риска для группы'
      examples.push({world:world==='A'?'После обвала':'Открытая дорога',strategy,planned,seconds,coins,
        cost:Math.round((coins+seconds/20)*10)/10,arrived,result,groupRisk:s.run?.paused==='blocked'})
    }
  }
  const trip=newLab({scenario:'fork'})
  const saleRecords=Object.values(collate(trip)).map(row=>row.chosen)
  walk(trip,'neck');walk(trip,'inner')
  const base=trip.coins
  for(const n of saleRecords)consign(trip,n.id,'Обоз')
  const first=trip.sales[0]
  consign(trip,saleRecords[0].id,'Артель')
  const duplicate=quote(trip,saleRecords[0],'Обоз')
  const upper=['own','archive'].map(method=>{
    const a=newLab({scenario:'fork',tier:'top'})
    const cash=a.coins,start=a.t
    if(method==='own'){
      sendTeam(a,'mark','west',false,false)
      teamAction(a,'return')
    }else buy(a,'archive')
    a.policy='market'
    startRoute(a,'west')
    return {method,arrived:a.pos===3,seconds:a.t-start,coins:cash-a.coins}
  })
  const vein=newLab({scenario:'fork'})
  walk(vein,'east')
  const ore=usable(vein).find(n=>n.kind==='ore')
  const options=[]
  for(const buyer of ['Обоз','Артель','Соседний капитан','Гильдия']){
    consign(vein,ore.id,buyer)
    options.push({buyer,received:vein.sales.at(-1).price,...valueOfSecrecy(vein)})
  }
  return {examples,upper,options,withoutOre:{outward:140-base,first:first.price,second:trip.sales.at(-1).price,again:duplicate.price,receipts:trip.coins-base,
    net:trip.coins-140,minerals:trip.book.filter(n=>n.kind==='ore').length}}
}
function eraPolicies(options){
  return Object.keys(POLICIES_YEARS).map(policy=>years({...options,policy}))
}
