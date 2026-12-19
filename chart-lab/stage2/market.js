// Market sheets predate the change. Prices depend on the advertised paper,
// its provenance and the relationship, never on a hidden obstruction.
const MERCHANTS=[
 // id, seller, advertising, keys, age in days, list price, reputation, root
 ['office','Гильдия','Обязательный отчёт до зарубки',['inner','neck'],4,0,85,'registry'],
 ['archive','Архив','Десятилетний западный план',['inner','neck','west'],3650,3,72,'old'],
 ['diary','Дневник погибшего','Неполный план и запись о тупике',['arc','neck','west'],64,5,55,'last'],
 ['scribe','Картограф','Копия восточной ветви артели',['east'],8,8,78,'salt'],
 ['skipper','Капитан','До озера западом',['inner','neck','west'],1,14,86,'oar'],
 ['wardens','Чистильщики','Запасной путь к воде с носилками',['arc','neck','east'],2,18,93,'white'],
 ['trader','Торговец','Переснятая копия артели',['east'],8,3,39,'salt'],
 ['broker','Перекупщик','Печать на коротком западном ходе',['west'],2,6,28,'wax'],
 ['scouts','Наёмная пара','Заказной осмотр выбранного устья',[],0,21,89,'contract']
]
const CLIENTS=['Гильдия','Обоз','Артель','Соседний капитан']
function offers(s){
  return MERCHANTS.map(([id,name,title,keys,days,price,rep,origin])=>{
    const age=days+(id==='scouts'?0:Math.floor((s.t-BASE)/DAY))
    const coins=price===0?0:Math.max(1,Math.round(price*(.8+rep/300)*(1.12-s.trust/400)*(.65+.35/(1+age/45))))
    return {id,name,title,days:age,price:coins,rep,origin,seconds:id==='scouts'?420:35,
      sold:s.bought.some(b=>b.id===id&&b.trip===s.trip)}
  })
}
function deliveredCopy(s,offer,k,discount=0){
  const g=terrain(s.map)
  const id=offer.id, commissioned=id==='scouts'
  const requested=commissioned?[k]:MERCHANTS.find(m=>m[0]===id)[3]
  if(commissioned)need(mouths(g,s.pos).some(e=>e.k===k))
  const price=Math.max(0,offer.price-discount)
  need(!offer.sold)
  moveTime(s,offer.seconds,price)
  for(const key of requested){
    const road=key==='arc'&&!g.edges.arc?'inner':key,e=g.edges[road]
    // The pair is the only offer that takes a new observation, after payment.
    const n=commissioned?observe(s,road,s.pos):observe({...s,epoch:0},road,e.a)
    const retold=offer.origin==='salt'
    if(id==='diary'&&key==='west'){
      // An old, mistaken inference from an unfinished drawing. The rest of
      // the line, its endpoint and its angle are intentionally thrown away.
      n.state='blocked';n.claim='deadend';n.metres=29
      n.line=cutLine(n.line,n.metres)
      n.angle=heading(n.line);n.to=null;n.mark=null
      n.reason='«Дальше стена». В дневнике ход назван тупиком. Замер оборвался у изгиба.'
    }else if(retold||id==='diary'||id==='broker'){
      const skew=retold?6:id==='broker'?38:-19
      const factor=retold?.94:id==='broker'?.54:1.2
      n.line=n.line.map(p=>rotate(p,skew,factor));n.metres=Math.round(n.metres*factor)
      n.angle=(n.angle+skew+360)%360
      n.reason=retold?'Оттиск артели «Соль» · один исходный лист.':
        id==='broker'?'Печать смазана. Продавец обещает короткую дорогу.':'Поля размыты. Часть пути восстановлена по памяти.'
    }
    const root='charts-origin-'+offer.origin+'-'+road+(commissioned?'-'+s.t:'')
    const at=commissioned?s.t-75:BASE-MERCHANTS.find(m=>m[0]===id)[4]*DAY
    const paper=issue(s,offer.name,n,{quality:offer.rep,foreign:true,root,at,trip:null,origin:offer.origin})
    receive(s,paper,commissioned?'Заказная разведка':discount?'Обмен с доплатой':'Получено у продавца')
  }
  s.bought.push({...offer,t:s.t,trip:s.trip,paid:price})
  noteEvent(s,offer.name+' · принято за '+price+' мед. и '+offer.seconds+' с')
}
function buy(s,id,k){
  free(s)
  deliveredCopy(s,need(offers(s).find(o=>o.id===id)),k)
}
function verifyStamp(s,id){
  free(s)
  const n=need(usable(s).find(n=>n.foreign&&n.id===id))
  need(!s.orders.some(o=>o.id===id))
  moveTime(s,120,2)
  const fake=n.origin==='wax'
  s.orders.push({id,t:s.t,fake,root:n.root})
  if(fake)s.picks[n.k]={mode:'doubt',t:s.t,k:n.k,id:null,trip:s.trip}
  noteEvent(s,fake?'Печать не совпала с реестром. Лист отложен.':'Цепочка копий установлена. Печать не гарантирует проходимость.')
}
function quote(s,n,buyer){
  // A second telling and a second drawing of an already sold secret
  // are not new discoveries. A later road survey may genuinely be new.
  const previous=s.sales.filter(q=>q.k===n.k&&(q.root===n.root||
    ['ore','pattern'].includes(n.kind)&&n.kind===q.sent.kind||
    n.kind==='road'&&!n.foreign&&q.sent.trip===n.trip&&q.sent.state===n.state))
  const duplicate=previous.some(q=>q.buyer===buyer)
  const forged=s.orders.some(o=>o.root===n.root&&o.fake)
  const fresh=condition(n,s.t,s.tier).fresh
  const factor=n.kind==='ore'?42:n.kind==='threat'?11:n.kind==='pattern'?8:n.state==='blocked'?17:13
  const base=factor*(.5+s.trust/100)*(fresh?1:.24)*(n.foreign?.5:1)*(buyer==='Гильдия'?.82:1)
  const price=duplicate||forged?0:Math.max(1,Math.round(base/(1+previous.length*1.35)))
  return {price,duplicate,forged,prior:previous.length}
}
function consign(s,id,buyer,exchange=false){
  free(s)
  need(CLIENTS.includes(buyer))
  const n=need(usable(s).find(n=>n.id===id&&['road','ore','pattern','threat'].includes(n.kind)))
  const q=quote(s,n,buyer);need(q.price>0,'Покупатель уже знает этот лист или обнаружен подлог')
  const target=offers(s).find(o=>o.id==='scribe')
  if(exchange)need(!target.sold&&s.coins>=Math.max(0,target.price-q.price))
  // Deliberately project a single subject. Siblings, notebook, crew and lode
  // are not copied as side effects of selling a road.
  const sent={k:n.k,kind:n.kind,root:n.root,at:n.at,trip:n.trip,source:n.source,from:n.from,to:n.to,
    metres:n.metres,line:n.line,mark:n.mark,state:n.state,reason:n.reason}
  s.sales.push(copy({buyer,t:s.t,price:exchange?0:q.price,sent,k:n.k,root:n.root,exchange}))
  if(exchange)deliveredCopy(s,target,null,q.price)
  else {moveTime(s,45);s.coins+=q.price}
  s.trust=clamp(s.trust+(n.origin==='wax'?-15:!n.foreign&&condition(n,s.t,s.tier).fresh?4:-1),0,100)
  noteEvent(s,buyer+(exchange?' · обменяли один лист':' · за один лист +'+q.price+' мед.')+(n.secret?' Место жилы раскрыто.':''))
}
function valueOfSecrecy(s){
  const n=usable(s).find(n=>n.kind==='ore')
  if(!n)return null
  const deals=s.sales.filter(d=>d.k==='ore')
  const price=deals.length?deals.reduce((sum,d)=>sum+d.price,0):quote(s,n,'Обоз').price
  // Option value only. No minerals or economic simulator are advanced.
  return {price,secret:!deals.length,privateOption:72,sharedOption:18,saleOption:price+18,now:deals.length?18:72}
}
function auditMarket(s){
  // Forecast visible before discovery. Realized costs come from the separate
  // counterfactual test, never a look at the current referee.
  return offers(s).map(o=>({...o,vsPersonalSeconds:380-o.seconds,vsPersonalCoins:3-o.price}))
}
