import {request,incident,timeline,choose,playerView,reality,H,cause} from './dara.mjs'
import assert from 'node:assert/strict'
const rows={}
const distribution={}
for(let i=0;i<1000;i++){
  const story=timeline(request,cause(i)),k=story.result.outcome
  distribution[k]=(distribution[k]||0)+1
}
assert.equal(Object.keys(distribution).length,3)
for(const [id,extra,choice,at] of [
  ['early',{},'help',36],['late',{},'help',48],['declined',{},'decline'],
  ['ignored',{},'ignore'],['no_player',{}],['patrol',{patrol:true}],
  ['silent',{relay:false}],['no_incident',{blocked:false}]
]){
  const decision=choice?choose(request,choice,31*H,at?at*H:null):null
  const story=timeline(request,{...incident,...extra},decision)
  rows[id]={...story,observations:[24,25,29,30,31,36,39,43,48,59,61].map(hour=>({
    hour,known:playerView(story,hour*H),people:reality(story,hour*H).people}))}
}
assert.equal(rows.early.result.outcome,'player_rescue')
for(const id of ['late','ignored','declined'])assert.deepEqual(rows[id].result,rows.no_player.result)
assert.equal(rows.patrol.result.outcome,'patrol_rescue')
console.log(JSON.stringify({request,rows,distribution},null,2))
