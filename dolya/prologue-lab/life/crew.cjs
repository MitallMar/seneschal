'use strict'
const people=require('./people.json')
const links=require('./links.json')
const crew=Object.fromEntries(people.map(p=>[p.id,p]))
const edges={hold:'Прикрыть',light:'Найти трещину',carry:'Вынести груз',trace:'Отыскать ход'}
const gates={
 open:['Принимает обычную долю',()=>true],
 safe:['Яр вернулся без травмы или прошла зима',s=>!s.hurt||s.year>1],
 sign:['Оставили знак вместе с Олешем',s=>s.p.finish==='sign'],
 light:['Вея познакомила после вспышки',s=>s.p.finish==='light'],
 work:['Провели смену с углём',s=>s.p.job==='coal'],
 care:['Поддержали товарища у брода или выросли при лекарях',s=>s.held||s.origin==='care'],
 wet:['Лично проверили воду или выросли у парома',s=>s.cross==='sound'||s.origin==='boat'],
 profit:['Есть выручка от собственного выхода',s=>s.positive||s.secondPay>0],
 stone:['Первый самостоятельный промысел у жилы',s=>s.p.job==='stone'],
 ridge:['Видели гребень с Дарой или поднялись к колесу сами',s=>s.p.route==='ridge'||s.cross==='high'],
 home:['Есть доступ к крытому месту для припасов',s=>s.p.home==='rent'||s.roof>0],
 taught:['Знакомый поручился за работу с инструментом',s=>s.tech||s.origin==='ink'||s.p.mate==='iva']
}
function available(s,id){
 const p=crew[id]
 if(!p||s.members.includes(id))return 'Уже с вами'
 if(s.left.includes(id))return 'После разрыва ищет другую группу'
 if(s.year===1&&s.hurt&&id==='yar')return 'Яр пока бережёт ногу'
 if(s.year===1&&id===s.p.mate&&s.comrade)return null
 return gates[p.gate][1](s)?null:gates[p.gate][0]
}
function link([a,b]){
 const l=links.find(r=>(r.a===a&&r.b===b)||(r.b===a&&r.a===b))
 if(l)return l
 const x=crew[a],y=crew[b]
 return {a,b,bond:'Первая общая смена',scene:x.name+' и '+y.name+' ещё не работали вместе. Оба хотят идти у ворота первыми. Проверенная рука нужна и у самой цепи, и в тылу.',
 left:'Первым идёт '+x.name+' · '+edges[x.edge].toLowerCase(),right:'Первым идёт '+y.name+' · '+edges[y.edge].toLowerCase(),
 team:'На пробе они меняются местами. У каждого теперь свой условный стук, обоим знаком чужой.'}
}
const trusts=['обида','настороженность','доверие','дружба']
function standing(s,id){
 if(s.left.includes(id))return 'вне отряда'
 const t=s.trust[id]??0
 return trusts[Math.max(0,Math.min(3,t+1))]
}
function change(s,id,n,reason){
 s.trust[id]=(s.trust[id]??0)+n
 s.relations.push({id,n,reason})
}
function ally(s){
 return s.original.every(id=>!s.left.includes(id)&&s.trust[id]>0)&&s.pair!=='split'
}
function recruit(s,id){
 if(available(s,id))throw Error('Недоступный спутник')
 s.members.push(id)
 const old=(id==='yar'&&!s.hurt)||(id===s.p.mate&&s.comrade)
 change(s,id,old?1:0,old?'Уже прикрывали друг друга у воды':'Договор на долю')
}
function promise(s,id,value){
 s.paths[id]={promised:value}
 if(value)change(s,id,1,'Слово на зиму')
}
function answer(s,id,help){
 const path=s.paths[id]
 path.help=help
 if(help){
   s.days++
   change(s,id,1,path.promised?'Обещание исполнено':'Нашлось время после первого отказа')
 }else if(path.promised){
   change(s,id,-3,'Нарушенное слово')
 }else change(s,id,0,'Условия известны заранее')
 if(!help&&(path.promised||s.trust[id]<0)){
   s.left.push(id)
   s.members=s.members.filter(x=>x!==id)
   path.exit=path.promised?'broken':'cold'
 }
}
function after(s,id){
 const p=crew[id],a=s.paths[id]
 if(a.exit==='broken')return p.name+' больше не ходит с вами. '+p.independent
 if(a.exit==='cold')return p.name+' отказывается ещё от одной общей зимы. '+p.independent
 return a.help?p.done:p.independent
}
module.exports={people,crew,links,edges,gates,available,link,change,standing,ally,recruit,promise,answer,after}
