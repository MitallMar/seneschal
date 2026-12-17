require('tsx/cjs')
const assert=require('node:assert/strict')
const {visit,game}=require('./browser.cjs')
const {simulate}=require('./play.ts')
const {play,parseRun}=require('../sim/game.ts')
const {legacy}=require('../sim/epilogue.ts')
const {version}=require('../sim/data.ts')
const {defaults}=require('../sim/new.ts')

const captures=process.argv.includes('--shots')
async function runCase(test,options={}){
  const u=await visit(options)
  const {page,check,browser}=u
  const hint=()=>page.locator('#hint').textContent()
  const capture=async name=>{if(captures)await u.shot(name)}
  const click=async(...steps)=>{
    for(const step of steps){
      await u.click(step)
      const error=await page.locator('#hint.notice.error').count()
      if(error)assert.fail('Click '+step+': '+await hint())
    }
  }
  const autosave=async(id=1)=>parseRun(await page.evaluate(k=>localStorage.getItem(k),'ustye.autumn.'+version+'.slot.'+id))
  const state=async()=>play(await autosave())
  try{
    await test({...u,click,autosave,state,hint,capture})
    await check()
    console.log('OK · '+test.name)
  }catch(e){
    console.error('Screen after failure:',(await u.read()).slice(-950))
    console.error('Notification:',await hint())
    throw e
  }finally{await browser.close()}
}
async function actions({page,start,click,state,autosave,check,hint}){
  await start()
  await click('open:letter.milen','open:site.clinic','do:build.clinic','close','do:reply.milen.ward')
  let s=await state()
  assert.equal(s.street.clinic.xp,4)
  assert.equal(s.folks.find(p=>p.id===2).injured,1)
  await click('open:site.forge','do:fund.forge','dismiss')
  await page.keyboard.press('KeyZ')
  s=await state()
  assert.equal(s.street.forge.xp,0)
  await click('open:gate','do:hire.12','do:hire.14','form')
  s=await state()
  assert.equal(s.master.sessions,2)
  assert.deepEqual(s.teams[2].members,[12,14])
  await click('open:hero.12','do:focus.12.0','dismiss','go:money','do:loan.10','do:repay.99')
  s=await state()
  assert.equal(s.debt,0)
  assert.equal(s.folks.find(p=>p.id===12).focus,0)
  const r=await autosave()
  await click('open:menu','open:slots','copy:2')
  assert.deepEqual(await autosave(2),r)
  const dl=page.waitForEvent('download')
  await click('download')
  const download=await dl
  const file=await download.createReadStream()
  const buf=[]
  for await(const part of file)buf.push(part)
  const data=Buffer.concat(buf)
  assert.deepEqual(parseRun(data.toString('utf8')),r)
  await click('dismiss','open:meetings','open:reset','reset')
  assert.equal((await autosave()).draft.length,0)
  await click('open:menu','open:slots')
  await page.locator('#import').setInputFiles({name:'invalid.json',mimeType:'application/json',buffer:Buffer.from('{}')})
  await page.locator('#hint.notice.error').waitFor()
  assert.match(await hint(),/Не удалось/)
  assert.equal((await autosave()).draft.length,0)
  await page.locator('#import').setInputFiles({name:'Autumn.json',mimeType:'application/json',buffer:data})
  await page.locator('dialog').waitFor({state:'hidden'})
  assert.deepEqual(await autosave(3),r)
  await page.reload()
  await click('resume:3')
  assert.deepEqual(play(await autosave(3)),s)
  await click('open:menu','open:slots','copy:4','dismiss','open:menu','setup','origin:word','portrait:9','new',
    'choose:2','replace')
  const a=await autosave(2)
  assert.equal(a.start.portrait,9)
  assert.equal(a.start.origin,'word')
  assert.deepEqual(await autosave(4),r)
  await check()
}
async function preparations({start,page,state,autosave,click,capture}){
  await start()
  await click('go:maze','route:3','open:fit.0')
  await capture('compare')
  const hire=page.locator('dialog .fit-row').filter({hasText:'Нанять · Ормак'})
  if(!await hire.isVisible())await page.locator('dialog summary').filter({hasText:'Другие варианты'}).click()
  await hire.click()
  let s=await state()
  assert.deepEqual((await autosave()).draftSlices,[2])
  assert.equal(s.teams[0].members.at(-1),12)
  await page.reload()
  await click('resume:1')
  await page.keyboard.press('KeyZ')
  assert.deepEqual((await autosave()).draft,[])
  assert.equal((await state()).folks.find(p=>p.id===12).status,'loose')
  await page.keyboard.press('KeyY')
  assert.deepEqual(await state(),s)
  await page.keyboard.press('KeyZ')
  await click('go:maze','route:3','open:fit.0')
  await page.locator('dialog .fit-row').filter({hasText:'Сигнальный шнур II'}).click()
  await click('review')
  assert.match(await page.locator('dialog').innerText(),/остался черновик/)
  await click('plan:0','assign','review','open:changes')
  await capture('changes')
  s=await state()
  assert.equal(s.teams[0].route,3)
  assert.equal(s.kit.find(x=>x.id===3).owner,0)
}
async function teamGrowth({start,click,state,page,capture}){
  await start()
  await click('open:gate','do:hire.12','do:hire.14','form','open:method.2')
  await capture('pair-lesson')
  assert.match(await page.locator('dialog').innerText(),/Кому держать щит/)
  await click('dismiss','do:order.2.0.train','review','seal','close')
  assert.equal((await state()).teams[2].joint[14],2)
  await click('review','seal','close','review','seal','close','open:neighbors')
  await capture('settlers')
  await click('dismiss','go:teams','team:0','open:method.0')
  await capture('method')
  await click('do:method.0.mentor','dismiss')
  assert.equal((await state()).teams[0].tactic,'mentor')
  await page.keyboard.press('KeyZ')
  assert.equal((await state()).teams[0].tactic,'')
  await page.keyboard.press('KeyY')
  assert.equal((await state()).teams[0].tactic,'mentor')
}
async function tradeForecast({start,click,state,page,capture}){
  await start()
  for(let turn=0;turn<2;turn++)await click('review','seal','close')
  const s=await state()
  const {ledger}=require('../sim/travel.ts')
  await click('review','open:receipts','open:destinations')
  assert.equal(ledger(s).dist.ok,0)
  await capture('routesummary')
  await click('consider:0.3.work')
  await capture('routeplan')
  assert.deepEqual(await state(),s)
  await click('assign','review','open:receipts')
  const old=ledger(await state()).dist.ok
  assert.ok(old>0&&old<1)
  await capture('routeweight')
  await click('do:weight.now')
  const n=ledger(await state()).dist.ok
  assert.ok(n>old)
  await capture('weightbetter')
  assert.match(await page.locator('dialog').innerText(),new RegExp(Math.round(n*100)+'%'))
  await click('close','seal','close')
  assert.equal((await state()).t,3)
}
async function rival({click,state,start,autosave,capture,page}){
  await start()
  const initial=await state()
  await click('open:gate','open:hero.12','open:roster.12.0','replace:roster.12.0.1.work')
  await capture('fitswap')
  await click('roster:12.0.1.work')
  assert.deepEqual((await state()).teams[0].members,[0,2,3,12])
  assert.deepEqual((await autosave()).draftSlices,[3])
  await page.keyboard.press('KeyZ')
  assert.deepEqual(await state(),initial)
  for(let turn=0;turn<4;turn++)await click('review','seal','close')
  const prior=await state()
  await click('go:town','open:rival')
  await capture('rival')
  await click('do:reference','dismiss')
  assert.equal((await state()).bid.result,'recommend')
  await page.keyboard.press('KeyZ')
  assert.deepEqual(await state(),prior)
  await click('open:rival','do:counter','dismiss')
  assert.equal((await state()).bid.result,'terms')
  await page.keyboard.press('KeyZ')
  await click('open:rival','open:site.yard','do:build.yard','do:fund.yard','dismiss','go:teams','team:0','do:order.0.1.train','review','seal','close')
  await click('open:site.yard','do:fund.yard','dismiss','go:teams','team:0','do:order.0.1.train','review','seal','close')
  assert.equal((await state()).bid.result,'stay')
}
async function settlement({click,state,capture,page}){
  await click('setup','mode:home','new','dismiss','open:site.lab','do:build.lab','dismiss','open:gate','open:invite')
  await capture('invitations')
  await click('do:invite.26','dismiss','review','seal','close','open:gate','do:hire.26','dismiss')
  assert.equal((await state()).folks.find(p=>p.id===26).status,'camp')
  for(let turn=1;turn<3;turn++)await click('review','seal','close')
  await click('open:plot')
  await capture('lots')
  await click('do:plot.street','dismiss')
  for(let turn=3;turn<6;turn++)await click('review','seal','close')
  await page.reload()
  await click('resume:1','open:plot')
  let s=await state()
  const {costLeft}=require('../sim/plots.ts')
  const {freeCash}=require('../sim/core.ts')
  while(freeCash(s)<costLeft(s,'street')){
    await click('dismiss','go:money','do:loan.15','go:town','open:plot')
    s=await state()
  }
  await click('do:deed','dismiss')
  const expanded=await state()
  assert.equal(expanded.teams.at(-1)?.name,'Речные')
  assert.equal(expanded.deed.opening,6)
  await capture('viewstreet')
  await page.keyboard.press('KeyZ')
  assert.deepEqual(await state(),s)
  await page.keyboard.press('KeyY')
  assert.deepEqual(await state(),expanded)
}
async function passiveLoss({start,click,state,autosave,page,capture}){
  await start()
  for(let i=0;i<9;i++){
    await click('review','seal')
    const s=await state()
    assert.equal(s.t,i+1)
    if(s.end){
      assert.equal(s.end,'lost')
      await click('open:ending')
      assert.match(await page.locator('#modalHead').innerText(),/откупщик/)
      await capture('loss')
      await click('retry')
      assert.equal((await autosave(2)).turns.length,0)
      assert.equal((await state()).end,'lost')
      return
    }
    await click('close')
  }
  assert.fail('Season did not end')
}
async function season({start,click,state,page,capture,autosave}){
  const model=simulate(defaults.seed,'risky')
  assert.equal(model.won,true)
  const plan=model.run.turns
  await start()
  for(let turn=0;turn<plan.length;turn++){
    if(turn===3){
      await page.goto(game)
      await click('resume:1')
    }
    // A survey can clear a refusal. Do it just before assigning the route.
    const steps=plan[turn].slice()
    for(let i=0;i<steps.length-1;i++){
      if(steps[i].startsWith('order.')&&steps[i+1].startsWith('survey.')){
        [steps[i],steps[i+1]]=[steps[i+1],steps[i]]
        i++
      }
    }
    for(const cmd of steps){
      const [op,a,b,c]=cmd.split('.')
      const d='do:'+cmd
      switch(op){
      case 'reply':await click('go:book','go:letters','open:letter.'+a,d);break
      case 'agree':await click('go:book','go:contracts',d);break
      case 'build':case 'path':case 'fund':
        await click('go:town','open:site.'+a,d)
        if(cmd==='path.clinic.one')await capture('branch')
        await click('dismiss')
        break
      case 'study':case 'talent':await click('open:master',d,'dismiss');break
      case 'hire':await click('open:gate',d,'dismiss');break
      case 'form':await click('open:gate','form');break
      case 'equip':case 'buy':
        await click('go:store','shelf:goods','pick:'+b,d)
        break
      case 'loan':case 'repay':case 'weight':await click('go:money',d);break
      case 'signal':case 'rescue':
        await click('go:maze','pick:'+a)
        if([5,7].includes(turn)){
          const before=await state()
          await click('open:finding.'+a)
          await capture(turn===5?'lamp-message':'island-message')
          if(turn===5){
            await click('do:signal.'+a+'.5','dismiss')
            assert.equal((await state()).teams[+a].active.aid,6)
            await page.keyboard.press('KeyZ')
            assert.deepEqual(await state(),before)
          }else{
            await click('close')
            await capture('changing-depth')
          }
        }
        await click(d)
        break
      case 'order':{
        await click('go:maze','pick:'+a,'route:'+b,'order:'+c)
        if(b==='7'&&turn===6)await capture('prepare-vi')
        if(await page.locator('[data-a="assign"]').count())await click('assign')
        else{
          const x=(await state()).teams[+a]
          assert.ok(x.order===c&&x.route===+b,'Cannot assign '+cmd+' at turn '+turn)
        }
        break
      }
      case 'survey':
        await click('go:maze','pick:0','route:'+a)
        if(!await page.locator('dialog[open]').count())await click('open:path.'+a)
        await click(d,'dismiss')
        break
      default:assert.fail('No visible path for '+cmd)
      }
    }
    if(turn===6){
      const standing=await state()
      await click('open:master','open:experience')
      await capture('xp')
      await click('close','open:personal')
      await capture('day')
      await click('do:day.ink.7','dismiss')
      assert.equal((await state()).routes[7].anchor,7)
      await page.keyboard.press('KeyZ')
      assert.deepEqual(await state(),standing)
      await click('open:master','open:personal','art:craft','do:day.craft.4','dismiss')
      assert.equal((await state()).kit.find(x=>x.id===4).quality,4)
      await page.keyboard.press('KeyZ')
      assert.deepEqual(await state(),standing)
      await click('open:master','open:personal','art:word','do:day.word.0','dismiss')
      assert.equal((await state()).master.days.at(-1).art,'word')
      await page.keyboard.press('KeyZ')
      assert.deepEqual(await state(),standing)
    }
    if(turn===7){
      await capture('november')
      const standing=await state()
      await click('go:book','go:letters','open:letter.bert')
      await capture('mentor')
      await click('do:reply.bert.teach','go:teams','team:2','open:hero.12','do:tutor.12.2','dismiss')
      const study=await state()
      assert.equal(study.folks.find(a=>a.id===18).status,'retired')
      assert.equal(study.cash,standing.cash)
      assert.equal(study.master.sessions,standing.master.sessions)
      await page.keyboard.press('KeyZ')
      await page.keyboard.press('KeyZ')
      assert.deepEqual(await state(),standing)
    }
    await click('review','seal')
    const s=await state()
    const expected=play({...model.run,turns:plan.slice(0,turn+1)})
    assert.equal(s.t,turn+1)
    assert.equal(s.collected,expected.collected,'plan '+turn)
    assert.equal(s.cash,expected.cash,'cash '+turn)
    console.log('Turn',s.t,'·',s.collected,'/',s.quota,'·',s.cash)
    if(turn===7){
      const t=s.tales.findIndex(x=>x.route===7&&x.turn===turn)
      assert.ok(t>=0)
      await click('open:tale.'+t)
      await capture('return-vi')
      await click('close')
    }
    if(!s.end)await click('close')
  }
  const s=await state()
  assert.equal(s.end,'won')
  assert.ok(legacy(s).visits>=2)
  assert.ok(s.tales.some(x=>x.route===7&&x.swap))
  await click('open:ending')
  await capture('win')
  await click('open:city')
  await capture('city')
  assert.match(await page.locator('dialog').innerText(),/Связки · 2 \/ 2/)
  await click('open:charter','open:city','close')
  assert.match(await page.locator('dialog').innerText(),/Ключ/)
  const before=await autosave()
  await page.reload()
  await click('resume:1')
  assert.match(await page.locator('#modalHead').innerText(),/Ключ/)
  assert.deepEqual(await autosave(),before)
}
async function alternative({page,start,click,state,autosave,capture}){
  await start()
  await click('review','seal','open:past.0')
  const change=(name,n)=>page.locator('dialog select[data-story="'+name+'"]').selectOption(String(n))
  assert.equal(await page.locator('dialog select[data-story="day"] option').count(),1)
  await change('choice',1)
  assert.match(await page.locator('dialog').innerText(),/сентяб/i)
  await click('close','close','open:menu','open:slots')
  const r=require('./sample-wins.ts').sampleWin(3)
  await page.locator('#import').setInputFiles({name:'case.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(r))})
  await page.locator('#modalHead').getByText(/Ключ/).waitFor()
  await click('open:past.0')
  await change('day',8)
  await change('order',2)
  assert.match(await page.locator('dialog').innerText(),/Грамота отозвана/)
  await capture('one-order')
  await change('choice',8)
  assert.match(await page.locator('dialog').innerText(),/214/)
  assert.deepEqual(await autosave(2),r)
  await click('open:retryAt.8','fork:8')
  const again=await autosave(3)
  assert.deepEqual(again.turns,r.turns.slice(0,8))
  assert.deepEqual(await autosave(2),r)
  assert.equal((await state()).t,1)
  await click('review','seal','open:ending')
  assert.deepEqual(await autosave(2),r)
  const three=play(await autosave(3))
  assert.equal(three.t,9)
  await page.reload()
  await click('resume:3')
  assert.match(await page.locator('#modalHead').innerText(),/Ключ|откупщик/)
}
async function shorts({click,page,autosave,capture}){
  await click('open:shorts')
  await capture('gallery')
  await click('short:0','open:plot','do:plot.street','dismiss')
  assert.equal(play(await autosave(1)).deed.plot,'street')
  await click('open:menu','title','open:shorts','short:1','plan:0')
  await capture('second-door')
  assert.equal(play(await autosave(2)).t,6)
  await click('open:menu','title','open:shorts','short:2')
  await capture('missing')
  await click('team:0')
  await capture('lost-r')
  await click('do:rescue.0.1','review','seal','close')
  assert.equal(play(await autosave(3)).folks.find(a=>a.id===0).status,'hired')
  await click('open:menu','title','open:shorts','short:3','plan:2','route:4','order:light','assign','review','seal','open:ending')
  const s=play(await autosave(4))
  assert.equal(s.end,'won')
  assert.equal(s.collected,212)
  assert.match(await page.locator('dialog').innerText(),/цель достигнута/)
  const before=await Promise.all([1,2,3,4].map(autosave))
  await click('open:past.0')
  await page.locator('dialog select[data-story="day"]').selectOption('8')
  await click('open:retryAt.8')
  const download=page.waitForEvent('download')
  await click('forkFile:8')
  const stream=await (await download).createReadStream()
  const pieces=[]
  for await(const b of stream)pieces.push(b)
  const copy=parseRun(Buffer.concat(pieces).toString('utf8'))
  assert.equal(copy.turns.length,8)
  assert.deepEqual(await Promise.all([1,2,3,4].map(autosave)),before)
}
async function panorama({page,click,autosave,capture}){
  await click('open:shorts','short:3','dismiss','open:land')
  const original=await autosave()
  const main=page.locator('dialog .pan-state'),canvas=page.locator('dialog canvas.life')
  assert.match(await main.innerText(),/9 из 10.*8 вкладчиков.*170 в план/)
  assert.equal(await canvas.getAttribute('data-month'),'2')
  const thumb=()=>canvas.evaluate(el=>{
    const d=el.getContext('2d').getImageData(0,0,el.width,el.height).data
    let x=0
    for(let i=3;i<d.length;i+=40)x+=d[i]
    return x
  })
  await page.waitForTimeout(330)
  const now=await thumb()
  await page.waitForTimeout(340)
  assert.ok(now>500)
  assert.notEqual(await thumb(),now)
  await capture('stan-now')
  await click('replace:land.0')
  assert.match(await main.innerText(),/5 из 10.*6 \/ 8 мест.*0 вкладчиков.*0 в план/)
  assert.equal(await canvas.getAttribute('data-month'),'0')
  await capture('stan-then')
  await click('replace:land.4')
  assert.match(await main.innerText(),/7 из 10.*72 в план/)
  assert.equal(await canvas.getAttribute('data-month'),'1')
  const zoom=page.locator('dialog .panorama-zoom'),view=page.locator('dialog .pan-view')
  await zoom.click()
  const matrix=()=>page.locator('dialog .pan-view .painting').evaluate(el=>getComputedStyle(el).transform)
  const before=await matrix()
  assert.match(before,/1\.65/)
  await view.focus()
  await page.keyboard.press('ArrowRight')
  assert.notEqual(await matrix(),before)
  await zoom.click()
  await click('replace:land.7')
  assert.match(await matrix(),/2\.4/)
  const b=await view.boundingBox()
  const drag=await matrix()
  await page.mouse.move(b.x+b.width*.5,b.y+b.height*.5);await page.mouse.down()
  await page.mouse.move(b.x+b.width*.2,b.y+b.height*.8,{steps:6});await page.mouse.up()
  assert.notEqual(await matrix(),drag)
  await capture('stan-path')
  await click('motion')
  assert.equal(await canvas.count(),0)
  await click('close','open:menu','motion','dismiss','open:land')
  assert.equal(await canvas.count(),1)
  await page.emulateMedia({reducedMotion:'reduce'})
  assert.equal(await canvas.isVisible(),false)
  await page.emulateMedia({reducedMotion:'no-preference'})
  assert.equal(await canvas.isVisible(),true)
  await click('dismiss')
  assert.deepEqual(await autosave(),original)
}
async function ancestry({click,page,state,capture,autosave}){
  await click('setup','portrait:9','rename')
  const rolled=await page.locator('#name').inputValue()
  assert.notEqual(rolled,'Мирта')
  await page.locator('#seed').fill('Сад на том берегу')
  await click('new','dismiss','go:teams','open:peoples')
  const a=await state()
  assert.equal(rolled,a.start.name)
  assert.equal(a.start.seed,'Сад на том берегу')
  const titles=page.locator('dialog .kin-face')
  assert.equal(await titles.count(),33)
  const tiles=await titles.evaluateAll(els=>els.map(el=>{
    const f=getComputedStyle(el.querySelector('.face'))
    return f.backgroundImage+' '+f.backgroundPosition
  }))
  assert.ok(tiles.every(k=>k.includes('blob:')))
  assert.equal(new Set(tiles).size,33)
  await capture('kin-peoples')
  for(const [k,n] of Object.entries(a.names)){
    await click('open:from.'+k)
    assert.equal(await page.locator('#modalHead').innerText(),n)
    assert.doesNotMatch(await page.locator('dialog').innerText(),/undefined|NaN|\{имя\}/)
    if(+k===1)await capture('kin-from')
    await click('close')
  }
  await click('dismiss','open:hero.1','open:from.1','replace:from.4','open:hero.4')
  assert.match(await page.locator('#modalHead').innerText(),/Дирр/)
  await click('dismiss','open:odds.0')
  await page.locator('dialog details summary').filter({hasText:'Наутро'}).click()
  assert.match(await page.locator('.tired-grid').innerText(),/Кирра/)
  await click('dismiss','go:town','open:site.forge','open:from.32')
  assert.equal(await page.locator('#modalHead').innerText(),a.names[32])
  await click('dismiss','review','seal','close','go:teams','open:people')
  const old=await autosave()
  await page.reload()
  await click('resume:1','go:teams','team:1')
  const team=await page.locator('.party-card .roster').innerText()
  assert.ok(team.includes(a.names[5])&&team.includes(a.names[10]))
  assert.deepEqual(await autosave(),old)
  assert.deepEqual((await state()).names,a.names)
}
async function trust({start,click,state,page,capture}){
  await start()
  const dialog=page.locator('dialog')
  await click('review','seal','open:words')
  assert.match(await dialog.innerText(),/Радко · Первый конец/)
  assert.match(await dialog.innerText(),/Кирра · Точная копия/)
  await click('open:vow.0','do:vow.0')
  assert.equal((await state()).vows[0].other,1)
  assert.match(await dialog.innerText(),/Назначьте ведущим · Кирра/)
  await click('plan:0')
  assert.match(await page.locator('#app').innerText(),/Назначьте ведущим · Кирра/)
  await click('open:vow.0','do:lead.0.1')
  assert.match(await dialog.innerText(),/План подходит/)
  await capture('word-lead')
  await click('dismiss','review')
  assert.match(await dialog.innerText(),/Радко · слово до 30 сен/)
  await click('seal','open:vow.0')
  assert.match(await dialog.innerText(),/Есть кому доверить верёвку/)
  assert.equal((await state()).vows[0].result,'kept')
  await capture('word-kept')
  await click('open:tale.2')
  assert.match(await dialog.innerText(),/Колесо/)
  await click('dismiss','go:teams','open:words','open:vow.1')
  assert.match(await dialog.innerText(),/Одно обещание в месяц/)
  await click('dismiss')
}
async function withoutStorage({page,click}){
  await page.addInitScript(()=>{Object.defineProperty(window,'localStorage',{get:()=>{throw Error('Storage disabled')}})})
  await page.reload()
  await click('setup','new','dismiss','review','seal','close','open:menu')
  assert.match(await page.locator('dialog').innerText(),/Запись заблокирована/)
  const dl=page.waitForEvent('download')
  await click('download')
  assert.match((await dl).suggestedFilename(),/\.json$/)
}
async function main(){
  const requested=process.argv.find(a=>a.startsWith('--only='))?.slice(7)
  for(const test of [actions,preparations,teamGrowth,tradeForecast,rival,settlement,alternative,shorts,ancestry,panorama,trust,season,passiveLoss,withoutStorage])if(!requested||test.name===requested)await runCase(test)
}
main().catch(e=>{console.error(e);process.exitCode=1})
