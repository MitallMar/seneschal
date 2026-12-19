'use strict'
const A=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path')
const G=require('./game.cjs'),{C,short}=G,S=require('./signal.cjs')
const m=require('./message.json')
const out=process.argv[2]
const emit=(name,data)=>{if(out)fs.writeFileSync(path.resolve(out,name+'.json'),JSON.stringify(data,null,2)+'\n')}
const ids=t=>t?t.split(' '):[]
const options=s=>G.page(s).choices.map(o=>o.id)
const run=(s,t)=>ids(t).reduce(G.step,s)
const start=(t='',world='A',kit='dry')=>run(G.begin(ids(G.kits[kit]),world),t)
const capture=s=>JSON.stringify([s.echo,G.page(s)])
const save=(first,world,path)=>({version:'prologue-life-2',first,world,path,mode:'life'})
function finish(s){
 for(let i=0;i<80;i++){
   if(s.scene==='last')return s
   const c=G.page(s).choices.find(a=>a.group!=='closed')
   A(c,s.scene);s=G.step(s,c.id)
 }
 throw Error('Нет конца')
}
const checkpoints=[]
function example(name,t,world='A',kit='dry'){
 const data=save(ids(G.kits[kit]),world,ids(t))
 const s=G.replay(data)
 checkpoints.push({name,data})
 emit('Путь-'+name,data)
 return s
}
const base='ring line boat child row'
const hire=base+' axle alone'
const e2=hire+' yar ruta both inspect pair'
const prep=e2+' walk work yes yes self help help go take four friends rest keep'
const alone=prep+' my'
const controlled=[
 ['знак','dry','ring line'],['потеря','ash','sound grab'],['поспешили','ash','ford grab'],['вспышка','lamp','high mate']
]
const starts=controlled.map(([name,kit,line])=>{
 const s=start(line,'A',kit)
 return {name,line,kit,amount:s.firstPay,injury:s.hurt,route:s.p.route,finish:s.p.finish}
})
A.deepEqual(starts.map(x=>[x.amount,x.injury]),[[8,false],[12,false],[0,true],[5,false]])
A(!options(start('','A','ash')).includes('spool'))
A(!options(start('','A','dry')).includes('sound'))
A(!options(start('ford')).includes('line'))
const same=(kit)=>start('ford back ink mother row free alone','A',kit)
A(!C.available(same('dry'),'olesh'));A(C.available(same('lamp'),'olesh'))
A(!C.available(same('lamp'),'iva'));A(C.available(same('dry'),'iva'))
// Меняется только одна запись первой доли.
const toggle=(from,to)=>G.kits.dry.replace(from,to).split(' ')
const press=ids=>G.begin(ids,'A')
A.deepEqual(options(press(toggle('rent','plan'))),['ring','sound','ford'])
A.deepEqual(options(press(toggle('ring','ridge'))),['high','spool','ford'])
A.notEqual(G.page(run(press(toggle('read','spark')),'ford')).choices.find(c=>c.id==='talent').label,G.page(start('ford')).choices.find(c=>c.id==='talent').label)
A(!options(run(press(toggle('coal','stone')),base)).includes('axle'))
A(!C.available(run(press(toggle('sign','more light').map(x=>x==='olesh'?'ruta':x)),base+' free alone'),'iva'))
A(C.available(run(press(toggle('olesh','ruta')),base+' free alone'),'iva'))
// У каждой доступной биографии есть продолжение.
const shortStops=[]
function old(s,first){
 const v=short.page(s)
 if(s.scene==='gate'){
   const n=G.begin(first,'A')
   A.equal(n.p.finish,s.finish)
   A.equal(n.members[1],s.mate)
   shortStops.push(first)
   return
 }
 for(const o of v.options)old(o.state,[...first,o.id])
}
old(short.start,[])
A.equal(shortStops.length,1080)
A.equal(C.people.length,20)
A.equal(new Set(C.people.map(x=>x.id)).size,20)
const seen=new Set()
for(const x of C.people){
 A(C.links.filter(l=>l.a===x.id||l.b===x.id).length>=2)
 for(const k of ['join','refuse','field','ask','kept','apart','done','leave','gift','independent','bio']){
   A(x[k].length>25,x.id+' '+k);A(!seen.has(x[k]));seen.add(x[k])
 }
}
A.equal(C.links.length,20)
A.equal(new Set(C.links.map(l=>[l.a,l.b].sort().join(','))).size,20)
function seats(a,b){
 for(const first of shortStops){
  const initial=G.begin(first,'A')
  for(const approach of ['high','sound','ring','ford']){
   if(!options(initial).includes(approach))continue
   const line=approach+' talent boat child row free alone',s=run(initial,line)
   if(!C.available(s,a)&&!C.available(s,b))return run(s,a+' '+b)
  }
 }
 throw Error('Невозможна пара '+a+' '+b)
}
for(const l of C.links){
 const pair=seats(l.a,l.b)
 A.equal(G.page(pair).title,l.bond)
 A(options(run(pair,'both direct')).includes('pair'))
 for(const side of ['a','b']){
  const s=run(pair,side+' direct')
  A(!options(s).includes('pair'))
  A.deepEqual(options(s).filter(k=>k.startsWith('use-')),['use-'+l[side]])
 }
}
for(const p of C.people){
 const s=seats(p.id,p.id==='ruta'?'sev':'ruta')
 const done=run(s,'both inspect pair walk save')
 for(const [first,last] of [['yes','help'],['yes','pass'],['no','help'],['no','pass']]){
   const u=run(done,first+' no self '+last+' pass')
   A.equal(u.left.includes(p.id),first==='yes'&&last==='pass')
   const text=C.after(u,p.id)
   A(text.includes(last==='help'?p.done:p.independent))
   A.equal(finish(u).scene,'last')
 }
}
const s1=start(hire)
A.equal(run(s1,'iva').scene,'refusal')
A.deepEqual(run(s1,'iva ok').members,[])
A.throws(()=>run(s1,'iva ok iva'))
A.throws(()=>run(s1,'yar yar'))
A.equal(start(base+' wait').orders.axle.at(-1).state,'taken')
A(!options(start(base+' wait')).includes('axle'))
const collapse='ford grab care mother door free alone yar ok ruta sev both direct tear walk work yes yes self pass pass go'
const recovery=example('Без-доли',collapse,'E','ash')
A.equal(recovery.scene,'replace')
A.deepEqual(recovery.left,['ruta','sev'])
A(!options(recovery).includes('ruta'))
A.equal(finish(recovery).scene,'last')
const makePit=(job,world)=>start(base+' free '+job+' yar ruta a ask',world)
const scout=makePit('survey','A')
A.equal(scout.coins,9);A(options(scout).includes('map'))
A.equal(run(scout,'map double').saved,true)
const late=makePit('porter','A')
A.equal(late.coins,12)
A(!options(run(late,'direct')).includes('double'))
const ret=run(late,'direct self walk save yes yes self help help go own four')
A(options(ret).includes('tip'))
const refusal=start(base+' free survey','D')
A.equal(refusal.orders.survey.at(-1).state,'refused')
A.equal(refusal.coins,12)
const port=makePit('porter','C')
A.equal(port.coins,7);A(options(run(port,'direct')).includes('double'))
const fall=start(hire+' yar ruta both direct self walk save yes yes self help help go')
A.equal(fall.orders.axle.at(-1).state,'failed')
A.equal(fall.follow,'repair')
A.equal(run(fall,'send').mission,'own')
A.equal(run(fall,'send four care').orders.repair.at(-1).state,'met')
const relay=start('high shore care ward row lamp alone iva nesha both direct pair walk stake yes yes self help help go send stay','C','lamp')
A.equal(relay.orders.relay.at(-1).state,'met')
A.equal(relay.thirdPay,5)
A.equal(relay.orders.witness.at(-1).state,'met')
const family=start(prep)
A.equal(family.family,'miss')
A.equal(start(prep.replace('yes yes self','yes yes pay')).family,'paid')
A.equal(start(prep.replace('work','stake')).family,'present')
A.equal(start(prep.replace('keep','buy')).roof,2)
const shared=run(family,'friend now listen hear')
const own=run(family,'my now listen hear')
A.equal(shared.coins-own.coins,3)
const probes={}
for(const world of ['A','B','C','D','E']){
 const s=start(alone.replace('axle','free'),world)
 if(['C','E'].includes(world)){
    A(!options(s).includes('now'))
    A.throws(()=>G.step(s,'ignore'));A(!finish(s).news)
    continue
 }
 probes[world]={}
 for(const choice of ['now','later','decline','ignore']){
    const d=G.step(s,choice),r=G.record(d),a=G.step(d,'listen'),k=G.step(a,'hear')
    A(!d.news&&!a.news);A.equal(d.decision.arrived_at_s,null)
    A.equal(k.news.outcome,r.result.outcome)
    A.equal(k.decision.choice,['now','later'].includes(choice)?'help':choice)
    A.equal(k.decision.arrived_at_s,choice==='now'?151200:choice==='later'?194400:null)
    A.equal('late' in k.news,k.decision.choice==='help')
    A.equal(options(k).includes('write'),choice!=='ignore')
    A(!S.known(m,r.d,r.result,r.learned,r.learned-1,'outpost').news)
    A.equal(S.known(m,r.d,r.result,r.learned,r.learned,'outpost').news.outcome,r.result.outcome)
    A.equal(finish(k).scene,'last')
    probes[world][choice]={decision:r.d,result:r.result,learned_at_s:r.learned}
 }
}
for(const tail of ['',' now',' now listen',' later listen',' decline listen',' ignore listen']){
 A.equal(capture(start(alone+tail,'A')),capture(start(alone+tail,'B')))
}
A(probes.B.now.result.resolved_at_s<m.delivered_at_s)
A.equal(probes.A.now.result.outcome,'together')
A.equal(probes.A.later.result.outcome,'evacuated')
A.equal(probes.A.decline.result.outcome,probes.A.ignore.result.outcome)
A.equal(probes.D.now.result.outcome,'others')
A.equal(S.hear(m,107999,'outpost'),null)
A.equal(S.hear({...m,delivered_at_s:null},200000,'outpost'),null)
A.equal(S.hear(m,108000,'elsewhere'),null)
A.deepEqual(S.hear(m,108000,'outpost'),m)
const rec=probes.A.now,d=rec.decision,r=rec.result
A.throws(()=>S.hear({...m,delivered_at_s:0},120000,'outpost'))
A.throws(()=>S.decide(m,'ignore',100000,'outpost'))
A.throws(()=>S.decide(m,'other',108000,'outpost'))
A.throws(()=>S.arrival(d,m.event_id,190000))
A.throws(()=>S.arrival(probes.A.ignore.decision,m.event_id,190000))
A.throws(()=>S.arrival({...d,arrived_at_s:null},m.event_id,108001-2))
A.throws(()=>S.verifyResponse(m,d,{...r,event_id:'dara-8-02'},200000))
A.throws(()=>S.verifyResponse(m,d,r,120000))
A.throws(()=>S.verifyResponse(m,d,{...r,resolved_at_s:125000},180000))
A(!S.known(m,d,r,null,1000000,'outpost').news)
A.equal(S.known(m,d,r,158400,151199,'outpost').decision.arrived_at_s,null)
emit('Дара-контроль',{input:m,examples:probes})
example('Перед-вестью',alone)
example('Тот-же-гонец',alone,'B')
example('Общий-ворот',hire+' yar ruta both inspect')
example('Дело-сестры','high shore care ward row lamp alone iva nesha both direct pair walk stake yes yes self help help go send','C','lamp')
A.throws(()=>G.replay({...checkpoints[0].data,path:['bad']}))
A.throws(()=>G.replay({...checkpoints[0].data,world:'X'}))
let n=0,seed=3719
const pick=a=>a[(seed=(Math.imul(seed,1664525)+1013904223)>>>0)%a.length]
const cover={},ends=new Set(),follow=new Set(),roster=new Set()
let longest=0,shortest=1000
for(const first of shortStops){
 const world=pick(Object.keys(G.cases)),steps=[]
 let s=G.begin(first,world)
 while(true){
  A(s.coins>=0);A.equal(s.coins,s.entries.reduce((v,r)=>v+r.n,0))
  A.equal(s.members.length,new Set(s.members).size)
  A(!s.members.some(x=>s.left.includes(x)))
  const page=G.page(s),opts=page.choices
  A(!/undefined|NaN|\[object Object\]/.test(JSON.stringify(page)))
  A.equal(new Set(opts.map(o=>o.id)).size,opts.length)
  if(s.scene==='last'){
    for(const [k,h] of Object.entries(s.orders)){
      A(['refused','taken','pass','failed','met','returned'].includes(h.at(-1).state),k)
      follow.add(k+'/'+h.at(-1).state)
    }
    ends.add(s.aim+'/'+s.kin+'/'+s.retire)
    break
  }
  if(s.scene==='pair')s.members.forEach(id=>roster.add(id))
  A(opts.length,s.scene)
  const id=pick(opts).id
  ;(cover[s.scene]??=new Set()).add(id)
  steps.push(id);A(steps.length<100)
  s=G.step(s,id)
 }
 if(n%31===0)A.deepEqual(G.replay(save(first,world,steps)),s)
 n++
 longest=Math.max(longest,steps.length);shortest=Math.min(shortest,steps.length)
}
A.equal(roster.size,20);A.equal(ends.size,18)
console.log({n,shortest,longest,scenes:Object.keys(cover).length,cast:roster.size,profiles:ends.size,agreements:follow.size,checkpoints:checkpoints.length})
