// Bundled after ui.mjs. Run in a headless browser at world.html#qa.
if(location.hash==='#qa'){
  const check=(ok,name)=>{if(!ok)throw Error(name)}
  const click=name=>$(name).click()
  function select(name,value){
    $(name).value=value
    $(name).dispatchEvent(new Event('change'))
  }
  check($('teams').children.length===10,'ten captains')
  $('teams').children[2].click()
  check($('focus').textContent.includes('Яр'),'focus')
  select('view','own')
  check($('sites').textContent.includes('нет данных')&&!$('teams').children[0].textContent.includes('Медный порог'),'hidden')
  select('view','world')
  select('example','duel')
  check($('decision').textContent.includes('Уступить'),'contact')
  click('save');click('yield');click('cancel')
  click('hour')
  check($('crew').textContent.includes('5 кг'),'cargo')
  click('open')
  check($('note').textContent.includes('Загружено'),'load')
  click('yield');click('commit');click('day')
  check(s.w.teams[0].delivered===5000&&s.w.teams[1].empty===1,'concession')
  select('rewind',4)
  check($('yield')&&s.commands.length===0,'rewind')
  for(const name of ['cover','solo']){
    select('example',name)
    click('day');click('day')
    check($('events').textContent.includes(name==='cover'?'10000 г':'Ранение'),'second trip '+name)
  }
  select('example','live')
  click('meet')
  check($('yield'),'skip')
  select('example','duel')
  click('play');click('play')
  check(timer===null,'pause')
  document.documentElement.dataset.check='passed'
}
