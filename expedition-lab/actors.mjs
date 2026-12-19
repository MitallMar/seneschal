const kit=['фонарь','верёвка','щит','оберег','кирка','укладка']
const roles=['Капитан','Разведчик','Страж','Маг','Мастер','Носильщик']
const names=['Лукьян','Рута','Лада','Дан','Фома','Олесь','Вера','Ася','Яша','Игнат','Мирон','Васса','Эрна']
// Actor locations are metres in a local staging area, or fraction of a route.
// A person has a stable slot. Each receipt attaches to exactly one carrier.
export function people(w,a,index=0) {
  const r=w.c.routes[a.route], at=a.phase==='site', moving=a.phase==='out'||a.phase==='back'
  const frac=moving? (a.phase==='out'?1-(a.until-w.t)/r.out:(a.until-w.t)/r.back):at?1:0
  const working=at&&a.reason==='Добыча'
  return Array.from({length:w.c.size},(_,slot)=>{
    const id=a.uid+'.p'+slot, hurt=a.injured===slot
    const worker=slot===Math.min(w.c.size-1,4)
    const activity=hurt?'Ранен':moving?'Переход':!at?'Отдых':
      working&&worker?'Добыча':a.reason==='Охрана'&&slot===2?'Отгоняет стаю':
      slot===1?'Ищет следы':slot===0?'Оценивает запас':slot===5?'Укладка':'Дозор'
    return {id,slot,name:slot?names[(a.id*5+slot)%names.length]:a.name,role:roles[slot],
      item:{id:id+'.kit',guard:slot===2,extract:worker,name:worker&&slot!==4?kit[slot]+' и кирка':kit[slot]},activity,frac,
      x:2+slot%3*1.6+(working&&worker ? .8 : 0),y:2+Math.floor(slot/3)*1.5+index*4,
      cargo:a.bag.filter(x=>x.slot===slot).map(x=>({...x})),hurt}
  })
}
export function scene(w,i) {
  const groups=w.teams.filter(a=>a.phase==='site'&&a.route===i)
  const actors=groups.flatMap((a,k)=>people(w,a,k))
  return {t:w.t,id:w.sites[i].id,actors,site:structuredClone(w.sites[i]),
    incidents:w.events.filter(e=>e.route===i&&e.t===w.t).map(e=>structuredClone(e))}
}
