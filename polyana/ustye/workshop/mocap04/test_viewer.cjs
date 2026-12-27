const {chromium}=require(process.env.PW_CORE||'playwright-core')
const assert=require('node:assert/strict')
const {pathToFileURL}=require('node:url')
const fs=require('node:fs'),path=require('node:path')
const root=path.resolve(process.argv[2]),prefix=process.argv[3]||'web'
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,
   args:['--disable-background-networking','--mute-audio','--enable-unsafe-swiftshader','--use-angle=swiftshader']})
 try{
  const p=await b.newPage({viewport:{width:1440,height:960}}),errors=[]
  p.setDefaultTimeout(30000)
  p.on('pageerror',e=>errors.push(String(e)))
  p.on('console',e=>{if(e.type()==='error')errors.push(e.text())})
  p.on('request',r=>{if(!/^(file|data|blob):/.test(r.url()))errors.push(r.url())})
  await p.goto(pathToFileURL(path.join(root,'index.html')).href)
  assert.deepEqual(errors,[])
  const shot=async label=>p.screenshot({path:path.join(root,'logs',prefix+'-'+label+'.png'),fullPage:true})
  const ready=async()=>p.waitForFunction(()=>pack[form]?.ready)
  await ready()
  await shot('open')
  const count=await p.evaluate(async()=>{
    function change(id,k){$(id).value=k;$(id).dispatchEvent(new Event('change'))}
    let cases=0,frames=0,assets=0
    const approved=[]
    for(const k of ['F03','F01','K01']){
      change('form',k)
      await new Promise((ok,fail)=>{
        let i=0
        function wait(){if(pack[form]?.ready)ok();else if(i++>300)fail(Error('texture'));else requestAnimationFrame(wait)}
        wait()
      })
      for(const take of [...$('take').options].map(x=>x.value)){
        change('take',take)
        for(const m of [...$('method').options].map(x=>x.value)){
          change('method',m)
          if(current.n!==original.n||current.q.length!==current.n*136||current.p.length!==current.n*102||
             current.x.length!==current.n*36||ground.length!==current.n*8||current.summary.method!==m||
             current.summary.key!==form||current.summary.clip!==TAKES[take].clip)throw Error('wrong bind')
          for(let f of [0,Math.floor(current.n/2)+1,current.n-1]){
            go(f)
            if(gl.getError()!==gl.NO_ERROR||$('frame').value!=f||
             /NaN|undefined|Infinity/.test(document.body.innerText))throw Error('frame '+f)
          }
          cases++;frames+=current.n
        }
      }
      const buf=new Uint8Array(scene.width*scene.height*4)
      gl.readPixels(0,0,scene.width,scene.height,gl.RGBA,gl.UNSIGNED_BYTE,buf)
      let bright=0
      for(let j=0;j<buf.length;j+=4)bright+=+(buf[j]>115)
      if(bright<300)throw Error('no visible material')
      approved.push(bright);assets++
    }
    return {cases,frames,approved,assets}
  })
  assert.equal(count.cases,68)
  await p.click('#hook')
  await p.click('#showEyes')
  await p.locator('#filmstrip').evaluate(img=>img.decode())
  assert.equal(await p.inputValue('#frame'),'148')
  assert(await p.evaluate(()=>values.tip[frame]>120))
  await shot('hook')
  await p.selectOption('#version','tuned')
  await p.click('#corrected')
  assert.equal(await p.inputValue('#frame'),'148')
  assert(await p.evaluate(()=>values.tip[frame]<1))
  await p.click('#double')
  assert(await p.evaluate(()=>current.mesh[frame]>80))
  await p.click('#fold')
  assert(await p.evaluate(()=>current.low[frame]<-30))
  await p.click('#corrected')
  assert(await p.evaluate(()=>current.low[frame]>=-.01))
  const eyes=await p.evaluate(async()=>{
    let n=0
    for(const entry of Object.values(EYES.clips)){
      const target=new Image()
      for(let j=0;j<entry.n;j++){
        target.src='view/shots/'+entry.tag+'-'+j+'.png'
        await target.decode()
        if(target.naturalWidth!==1344||target.naturalHeight!==448)throw Error('missing views')
        n++
      }
    }
    return n
  })
  assert.equal(eyes,337)
  await p.click('#showEyes')
  await p.click('[data-paint="0"]')
  await p.selectOption('#form','F03')
  await p.selectOption('#take','F03-F03_Snatch')
  await p.selectOption('#method','capture')
  await p.selectOption('#step','1')
  let t=Number(await p.inputValue('#frame'))
  await p.click('#next')
  assert.equal(Number(await p.inputValue('#frame')),t+1)
  await p.click('#prev')
  assert.equal(Number(await p.inputValue('#frame')),t)
  await p.click('#play')
  await p.waitForFunction(t=>Number(document.getElementById('frame').value)!==t,t)
  await p.click('#play')
  for(const name of ['mesh','rot','low','tip']){
    await p.click('[data-jump='+name+']')
    assert(await p.evaluate(name=>values[name][frame]===(name==='low'?Math.min(...values[name]):Math.max(...values[name])),name))
  }
  await p.click('#bones');await p.click('#focus');await p.click('[data-paint="2"]')
  await shot('joint')
  await p.click('#reset')
  await p.click('[data-tab=film]')
  const films=await p.evaluate(async()=>{
    let n=0
    for(const key of Object.keys(VIDEOS)){
      $('trial').value=key
      for(const c of ['out','in']){
        $('direction').value=c
        for(let i=0;i<33;i++){
          $('filmFrame').value=i;film()
          await Promise.all([$('movie').decode(),$('command').decode()])
          if($('movie').naturalWidth!==864||$('command').naturalHeight!==288)throw Error('bad video panel')
          n++
        }
      }
    }
    return n
  })
  await p.click('#apex');await p.click('#filmNext')
  assert.equal(await p.inputValue('#filmFrame'),'17')
  await shot('film')
  await p.click('[data-tab=field]')
  const distance=await p.evaluate(async()=>{
    let n=0
    for(const m of ['final','capture'])for(const k of Object.keys(FIELD))for(const i of [0,90,180,270])for(const l of ['day','camp','ink']){
      $('fieldMethod').value=m
      $('subject').value=k;$('view').value=i;$('light').value=l;field()
      for(const a of all('#fieldImages img')){
        await a.decode()
        if(a.naturalWidth!==640||a.naturalHeight!==360)throw Error('field size')
        n++
      }
    }
    return n
  })
  assert.equal(distance,480)
  await shot('field')
  for(const a of await p.locator('a').all())assert(fs.existsSync(path.resolve(root,await a.getAttribute('href'))))
  for(const width of [340,390,768,1024,1440,1920]){
    await p.setViewportSize({width,height:900})
    for(const mode of ['field','film','compare']){
      await p.click('[data-tab='+mode+']')
      assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),mode+' width '+width)
      assert(!/NaN|undefined|Infinity/.test(await p.locator('body').innerText()))
    }
    if(width===390)await shot('narrow')
  }
  assert.deepEqual(errors,[])
  console.log('VIEW_OK',count,films,distance,eyes,'offline · six widths')
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})
