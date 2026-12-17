// Грубая проверка годового масштаба. Это три сметы, а не прогон симуляции.
// Все доли считаем в сотых долях монеты. Дробные остатки можно копить до конца года.
import assert from 'node:assert/strict'

const ladder=[
  {tier:'I–II',runs:10,price:10,size:2},
  {tier:'III–IV',runs:6,price:50,size:4},
  {tier:'V–VI',runs:2,price:200,size:4},
  {tier:'VII–VIII',runs:2,price:250,size:6}
]
const mix=[
 ['Постой и оборот',6,4,2,0],
 ['Смена у старших',4,3,2,1],
 ['Дальняя добыча',2,2,2,2]
]
const plan=100, fees=4, share=6
const needed=plan*100/fees
const season=[6,6,6,6,8,8,8,8,8,8,12,12] // Сгруппировано по ставке, не по календарю.
const fixed=season.reduce((a,b)=>a+b,0)
const local=v=>v*share/100
const flat=12*12
const fromUpper=v=>Math.min(v,1800)+Math.max(v-1800,0)/5
const onTime=v=>Math.max(0,needed-v)
const total=list=>list.reduce((a,b)=>a+b,0)
function budget([name,...counts]){
 const trips=ladder.map((tier,i)=>tier.runs*counts[i])
 const goods=ladder.map((tier,i)=>tier.price*trips[i])
 const near=goods[0]+goods[1]
 const gross=fromUpper(near)+goods[2]+goods[3]
 const bookings=total(counts.map((n,i)=>n*ladder[i].size))
 // Две отдельные неприятности. Потеря десятой части верхнего товара из-за задержки.
 // Либо у каждой дальней группы один из двух выходов приносит лишь 150.
 const stalls=fromUpper(near*9/10)+goods[2]+goods[3]
 const mist=gross-counts[2]*(200-150)-counts[3]*(250-150)
 return {name,teams:total(counts),bookings,trips:total(trips),near,gross,
   sent:gross*fees/100,extra:local(gross)-fixed,stalls,shortA:onTime(stalls),
   mist,shortB:onTime(mist)}
}
const annual=mix.map(budget)
assert.equal(needed,2500)
assert.equal(fixed,96)
assert.equal(local(needed)-flat,6)
assert.equal(local(needed)-fixed,54)
assert.deepEqual(annual.map(o=>[o.teams,o.bookings,o.trips,o.gross,o.sent,o.extra,o.stalls,o.mist]),
 [[12,36,88,2600,104,60,2420,2500],[10,34,64,2600,104,60,2470,2400],[8,32,40,2600,104,60,2520,2300]])
console.table(annual)
const simple=9*6*50
assert.equal(simple,2700)
assert.equal(fromUpper(simple),1980)
let count=0,upperWins=0,allWins=0,limit=0
for(let n=8;n<=12;n++)for(let early=0;early<=n;early++){
 const mid=n-early
 const sum=early*100+mid*300
 count++
 if(sum>=needed)allWins++
 const gross=fromUpper(sum)
 if(gross>=needed)upperWins++
 limit=Math.max(limit,gross)
}
assert.equal(count,55)
assert.equal(allWins,16)
assert.equal(upperWins,0)
assert.equal(limit,2160)
const per=t=>t.price*t.runs*70/(100*t.size)
const fairPrice=per(ladder[2])*ladder[3].size*100/(70*ladder[3].runs)
assert.equal(per(ladder[2]),70)
assert.equal(fairPrice,300)
assert.equal(.75*(3600-1800)+1800,3150)
console.log({needed,fixed,flat,count,allWins,upperWins,limit,fairPrice})
console.log('OK · спрос на верхний товар, три сметы и два отдельных срыва')
