// Independent cohort experiment. Use the same map, world shocks and queries
// for every policy. A party can read only its own papers and the public shelf.
// Ground truth is consulted only for a new survey, an attempted visit or scoring.
const POLICIES_YEARS={sealed:'Секреты',common:'Общие отчёты',paid:'Продажа копий',heirs:'Продажа и наследники',flood:'Бесплатная полная сверка'}
function years({map='amethyst',seed=3417,span=35,count=36,policy='heirs'}={}){
  need(MAPS[map]&&Number.isInteger(span)&&span>=20&&span<=50&&Number.isInteger(count)&&count>=20&&count<=80&&POLICIES_YEARS[policy])
  const routes=Object.values(terrain(map).edges)
  const topics=Object.keys(TIERS).flatMap(tier=>routes.map(e=>({tier,k:e.k,id:tier+'-'+e.k,metres:e.metres})))
  const target='deep-west'
  const truth=Object.fromEntries(topics.map(q=>[q.id,1]))
  const teams=Array.from({length:count},(_,i)=>({id:i,papers:{},visits:0,sold:0,profit:0,surveys:0,errors:0,inherit:0,lost:0}))
  const library={},offers={},notes=[],story=[],periods=[]
  const metrics={surveys:0,routine:0,useful:0,trades:0,revenue:0,payments:0,lost:0,wrong:0,stale:0,oriented:0,
    missed:0,visits:0,known:0,departures:0,deaths:0,inherited:0,forgotten:0,savedSeconds:0,seconds:0,publications:0,secrets:0}
  const current=(claim,q,d)=>claim&&d-claim.day<=TIERS[q.tier].road
  function storyOf(q,year,team,reason,paper){
    if(q.id===target)story.push({year,team:team?team.id+1:null,reason,paper:paper?.id,source:paper?paper.owner+1:null})
  }
  function stamped(team,q,day,year,always=false){
    const old=team.papers[q.id]||library[q.id]
    const wrong=!always&&roll(seed,map,team.id,q.id,day,'error')<.035
    const paper={id:notes.length+1,topic:q.id,day,owner:team.id,open:wrong?1-truth[q.id]:truth[q.id]}
    notes.push(paper)
    metrics.surveys++;team.surveys++;team.profit-=4;metrics.seconds+=380
    if(old&&old.open===truth[q.id]&&day-old.day<=365){metrics.routine++}
    else metrics.useful++
    if(old&&old.open!==paper.open)storyOf(q,year,team,'Повторный осмотр изменил запись',paper)
    else if(!old)storyOf(q,year,team,'Впервые сняли ход',paper)
    team.papers[q.id]=paper
    const crossing=q.k==='inner'||q.k==='neck'
    if(policy==='common'||policy==='flood'||(policy!=='sealed'&&crossing)){
      library[q.id]=paper;metrics.publications++
      storyOf(q,year,team,'Сдали копию в гильдию',paper)
    }else if(['paid','heirs'].includes(policy)){
      offers[q.id]=paper;storyOf(q,year,team,'Выставили копию',paper)
    }else metrics.secrets++
    return paper
  }
  for(let y=1;y<=span;y++){
    const start={...metrics}
    for(let season=0;season<4;season++){
      const d=(y-1)*365+season*91
      for(const q of topics){
        const rate=TIERS[q.tier].change
        if((q.id===target&&[5,12,19].includes(y)&&season===0)||roll(seed,map,q.id,d,'shift')<rate*.6){
          truth[q.id]=1-truth[q.id]
          storyOf(q,y,null,'Сдвиг в мире. Старые листы не обновились.')
        }
        // Paid-for public survey has an explicit cost, even if it is routine.
        if(policy==='flood')stamped(teams[(y+season)%count],q,d,y,true)
      }
      for(const team of teams){
        const i=team.id
        const departure=(y===3&&season===0&&i===0)||roll(seed,map,y,season,i,'leave')<.035
        if(departure){
          const died=roll(seed,y,season,i,'death')<.31
          metrics.departures++;if(died)metrics.deaths++
          for(const [key,p] of Object.entries(team.papers)){
            const keep=policy==='heirs'&&roll(seed,i,key,y,'legacy')<(died?.68:.96)
            const q={id:key}
            if(keep){
              team.inherit++;metrics.inherited++
              if(p.owner===i)storyOf(q,y,team,'Копия осталась сменщику',p)
            }else{
              delete team.papers[key];metrics.forgotten++
              if(p.owner===i)storyOf(q,y,team,died?'Лист у погибшего утрачен':'Лист уходит с проводником',p)
              if(offers[key]?.id===p.id)delete offers[key]
            }
          }
        }
        const forced=season===0&&((y===1&&i<2)||(y===3&&i===0)||(y===5&&i===1))
        const q=forced?topics.find(t=>t.id===target):topics[Math.floor(roll(seed,map,d,i,'where')*topics.length)]
        const own=team.papers[q.id],pub=library[q.id],sale=offers[q.id]
        let n=own
        if(pub&&(!n||pub.day>n.day))n=pub
        metrics.visits++;team.visits++
        if(n)metrics.known++
        if(!current(n,q,d)&&current(sale,q,d)&&sale.owner!==i){
          const value=3
          metrics.trades++;metrics.payments+=value;metrics.revenue+=value
          teams[sale.owner].sold++;teams[sale.owner].profit+=value
          team.profit-=value;n=sale;team.papers[q.id]=n
          storyOf(q,y,team,'Купили лист у отряда '+(n.owner+1),n)
        }
        if(n&&!current(n,q,d))metrics.stale++
        const risk=!!n&&!current(n,q,d)&&roll(seed,map,d,i,'risk')<.18
        if(!current(n,q,d)&&!risk)n=stamped(team,q,d,y,y===1&&season===0&&i===0)
        else {metrics.savedSeconds+=380;team.profit+=4}
        if(n.open!==truth[q.id]){
          team.errors++;metrics.wrong++
          if(!n.open)metrics.missed++
          else{
            team.lost++;metrics.lost++;team.profit-=8
            metrics.seconds+=600;metrics.savedSeconds-=600
            storyOf(q,y,team,'Старое обещание подвело. Пришлось искать выход',n)
          }
        }else metrics.oriented++
        metrics.seconds+=q.metres
      }
    }
    let accessible=0,fresh=0,accurate=0
    for(const team of teams)for(const q of topics){
      const candidates=[team.papers[q.id],library[q.id],offers[q.id]].filter(Boolean).sort((a,b)=>b.day-a.day)
      if(!candidates.length)continue
      accessible++
      const n=candidates[0]
      if(current(n,q,(y-1)*365+273))fresh++
      if(n.open===truth[q.id])accurate++
    }
    const percent=n=>Math.round(1000*n/(count*topics.length))/10
    periods.push({year:y,accessible:percent(accessible),fresh:percent(fresh),correct:percent(accurate),
      surveys:metrics.surveys-start.surveys,routine:metrics.routine-start.routine,trades:metrics.trades-start.trades,
      wrong:metrics.wrong-start.wrong,records:notes.length,bytes:new TextEncoder().encode(JSON.stringify(notes)).length})
  }
  const distribution=teams.map(t=>{
    const {papers,...data}=t
    return {...data,papers:Object.keys(papers).length}
  })
  return {map,seed,policy,count,span,metrics,periods,distribution,story,final:periods.at(-1)}
}
