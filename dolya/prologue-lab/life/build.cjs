'use strict'
const fs=require('node:fs'),path=require('node:path')
const {people,links,gates}=require('./crew.cjs')
const out=path.resolve(process.argv[2]||path.join(__dirname,'../../../../out/stage2'))
fs.mkdirSync(out,{recursive:true})
const read=k=>fs.readFileSync(path.join(__dirname,k),'utf8')
const write=(k,t)=>fs.writeFileSync(path.join(out,k),t)
const parts=['../story.cjs','people.json','links.json','message.json','cases.json','replies.json','crew.cjs','family.cjs','orders.cjs','signal.cjs','game.cjs','ui.cjs']
const bundle=parts.map(k=>{
 const key=k.startsWith('../')?k:'./'+k
 const body=(k.endsWith('.json')?'module.exports=':'')+read(k)
 if(/<\/script/i.test(body))throw Error('script tag')
 return 'files["'+key+'"]=function(module,require){\n'+body+'\n};'
}).join('\n')
const js='(()=>{const files={},cache={};function load(k){if(!cache[k]){const m={exports:{}};files[k](m,load);cache[k]=m.exports}return cache[k]}\n'+bundle+'\nload("./ui.cjs")})();'
write('Крытый-ряд.html',read('book.in').replace('/*BUNDLE*/',()=>js))
const names=Object.fromEntries(people.map(p=>[p.id,p.name]))
const lines=['# Крытый ряд · двадцать спутников','Для постановщика. Включает развязки. Все имена и разрешения на наём пробные. На любой странице пути выбирайте «Книга» для уже известных сведений.','В группе из двух спутников можно разыграть две личные линии. После отказа в первый год доступна поздняя помощь. Пообещать и подвести означает разрыв. После честного отказа персонаж строит собственную судьбу. Враждебность с последующего выхода тоже может привести к уходу.']
for(const p of people){
 const l=links.filter(r=>r.a===p.id||r.b===p.id)
 lines.push('## '+p.name+' · '+p.role,p.bio+' '+p.goal,
 '**Найм.** '+gates[p.gate][0]+'. «'+p.join+'»',
 '**Отказ.** «'+p.refuse+'»','**В походе.** '+p.field,
 '**Первый год.** '+p.ask,'- '+p.pledge+'\n- '+p.no,
 '**Второй год с обещанием.** '+p.kept,'**После честного отказа.** '+p.apart,'- '+p.act+'\n- '+p.alternative,
 '**Третий год с помощью.** '+p.done+' '+p.gift,'**Отдельная судьба.** '+p.independent,'**Уход после разрыва.** «'+p.leave+'»',
 '**Общие истории.** '+l.map(r=>names[r.a===p.id?r.b:r.a]+' · '+r.bond.toLowerCase()).join(', ')+'.')
}
lines.push('# Двадцать общих историй')
for(const l of links)lines.push('## '+names[l.a]+' и '+names[l.b]+' · '+l.bond,l.scene,'- '+l.left+'\n- '+l.right,'**Если уступят друг другу.** '+l.team)
write('Поручения.json',JSON.stringify(require('./orders.cjs').tasks,null,2)+'\n')
write('Спутники.md',lines.join('\n\n')+'\n')
for(const k of parts.filter(k=>k.endsWith('.json')))write(k,read(k))
for(const k of ['README.md','REPORT.md','SCENES.md','EVENTS.md'])if(fs.existsSync(path.join(__dirname,k)))write(k,read(k))
console.log('Готово',out)
