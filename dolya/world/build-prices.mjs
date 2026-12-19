import {readFileSync,writeFileSync} from 'node:fs';
import {parties,budget} from '../economy04/design.mjs';
import {profiles,price,rows,reference,sources,groups,compare} from './prices.mjs';
import {strict as assert} from 'node:assert';
const data=profiles.map(({crew,role,...profile})=>{
 const a=parties[crew], b=budget(crew), cost=b.personalCosts[a.roles.indexOf(role)];
 const monthly=k=>Math.round(cost[k]*b.rate*1e6)/1e6;
 return {...profile,field:a.field,period:a.days,shares:b.shares,cost:b.expedition,
  basket:(cost.full-cost.kit)*b.rate,reserve:monthly('kit'),items:['food','bed','housing','family','remit','leisure'].map(monthly)};
});
assert.equal(new Set(rows.map(r=>r[0])).size,rows.length);
for(const [id,,name,,value,low,high,src] of rows){
 assert(name&&value>=0&&(!src||sources[src]&&low<=value&&value<=high),id);
}
assert.equal(price.enchanted,price.sword+2*price.nut+price.mage);
assert.equal(price.evening,price.beer+2*price.pie);
assert.equal(price.meal,price.bread/2+price.pie+price.eggs/2+price.greens+price.bird/2);
for(const [i,p] of data.entries()){
 assert(Math.abs(p.basket-p.items.reduce((s,v)=>s+v,0))<.00001);
 const r=compare(i,p.gross,10,p.basket,p.reserve,p,price);
 assert(Math.abs(r.total-[102.8,243+1/3,243+1/3,8400/41][i])<.00001);
 assert(Math.abs(compare(i,r.needed,10,p.basket,p.reserve,p,price).after)<.00001);
}
const v=g=>compare(1,g,10,107,10,data[1],price);
assert(Math.abs(v(2200).free-96-1/3)<1e-6);
assert(Math.abs(v(1500).after-4-2/3)<1e-6);
assert(Math.abs(v(2000).goalGross-2000)<1e-6);
assert(v(0).pot===-320&&v(0).free===-107);
const file=name=>new URL(name,import.meta.url);
const html=readFileSync(file('price-page.in'),'utf8').replace('/*DATA*/','const {data,price,rows,sources,reference,groups}='+JSON.stringify({data,price,rows,sources,reference,groups})+';\n'+compare.toString());
if(process.argv.includes('--check'))assert.equal(readFileSync(file('prices.html'),'utf8').replaceAll('\r\n','\n'),html.replaceAll('\r\n','\n'));
else writeFileSync(file('prices.html'),html);
console.log('PASS',rows.length,'price rows, 4 budgets, parity, no income, upgrades, HTML');

const {runInNewContext}=await import('node:vm');
const element=()=>({children:[],setAttribute(){},add(x){this.children.push(x)},append(x){this.children.push(x)}});
const dom=Object.fromEntries([...html.matchAll(/ id="(\w+)"/g)].map(m=>[m[1],element()]));
const document={getElementById:id=>dom[id],createElement:element};
runInNewContext(html.match(/<script>([\s\S]*?)<\/script>/)[1],{document,Option:class {}},{timeout:2000});
assert.equal(dom.tabs.children.length,4);
assert.equal(dom.cash.textContent,'71,33 мед.');
assert(dom.time.textContent.includes('4 × 30'));
dom.stay.value='lease';dom.stay.onchange();
assert.equal(dom.cash.textContent,'66,33 мед.');
dom.stay.value='old';dom.stay.onchange();
assert.equal(dom.cash.textContent,'96,33 мед.');
assert(dom.time.textContent.includes('3 × 30'));
dom.gross.value=1500;dom.gross.oninput();
assert.equal(dom.cash.textContent,'14,67 мед.');
assert(dom.left.innerHTML.includes('4,67'));
for(const tab of dom.tabs.children){
 tab.onclick();
 for(const amount of [0,720,1500,3600]){
  dom.gross.value=amount;dom.gross.oninput();
  assert(!/NaN|undefined|Infinity/.test(dom.left.innerHTML+dom.time.textContent+dom.bars.innerHTML+dom.risk.textContent));
 }
}
for(const button of dom.filters.children){button.onclick();assert(dom.catalog.innerHTML.includes('<tr>'))}
dom.filters.children[0].onclick();
assert.equal(dom.catalog.innerHTML.split('<tr>').length-1,rows.length);
console.log('PASS page script, four stages, zero sales, catalogue filters');
