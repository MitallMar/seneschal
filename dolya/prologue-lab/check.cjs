const assert=require('node:assert/strict')
const fs=require('node:fs'), path=require('node:path')
const {start,walk,page,bills,end}=require('./story.cjs')
const paths=[0,0], variants=[new Set(),new Set()]
const reached=new Set()
function visit(s,ids=[]){
  assert(ids.length<16)
  const p=page(s)
  assert(!/undefined|NaN/.test(JSON.stringify(p)))
  reached.add(s.scene)
  const choices=p.options.map(o=>o.id)
  assert.equal(choices.length,new Set(choices).size)
  if(s.scene==='danger') assert.deepEqual(choices,[s.route==='ring'?'pull':'splash','light','chase'])
  if(s.scene==='home') assert.deepEqual(choices,s.finish==='chase'?['plan']:['rent','plan'])
  if(s.scene==='hire') assert.deepEqual(choices,['ruta','sev',...({light:['iva'],sign:['olesh']}[s.finish]||[])])
  if(!choices.length){
    assert.equal(s.scene,'gate')
    assert.deepEqual(walk(ids),s)
    const {skip,hand,mica,...ready}=s
    variants[+skip].add(JSON.stringify(ready))
    paths[+skip]++
    return
  }
  for(const o of p.options)visit(o.state,[...ids,o.id])
}
visit(start)
const profiles=2*(2*3+2*2+2*3+1*2)*3*2 // пути × (вечера × кандидаты для каждого исхода) × выучка × цель
assert.deepEqual(paths,[4*profiles,profiles])
assert.equal(variants[0].size,profiles)
assert.deepEqual(variants[0],variants[1])
for(const [kind,[n]] of Object.entries(end)){
  const [income,duty,fee,share,pot,days]=bills[n]
  assert.equal(n,({pull:2,splash:2,sign:1,light:1,chase:0})[kind])
  assert.equal(income,n*60)
  assert.equal(duty,income/5)
  assert.equal(fee,income/10)
  const net=income-duty-fee-19
  assert.equal(share,Math.max(0,Math.floor(net*4/5)/4))
  assert.equal(net,share*4+pot)
  assert.equal(11+share-5.5*days,[0,10,18.5][n])
}
const invalid=['play ridge seam self more pull','skip ring splash','skip ridge chase rest rent',
 'play ring mica help sign rest plan read iva','skip ridge light rest plan spark olesh','skip ring sign rest plan read ruta coal coal']
for(const line of invalid)assert.throws(()=>walk(line.split(' ')),/Невозможный/)
console.log({scenes:reached.size,paths,variants:variants[0].size,negative:invalid.length})
if(process.argv[2]){
 const read=f=>fs.readFileSync(path.join(__dirname,f),'utf8')
 const html=read('read.in').replace('/*STORY*/',()=>read('story.cjs'))
 assert(!html.includes('/*STORY*/'))
 fs.writeFileSync(process.argv[2],html)
}
