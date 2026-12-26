// Headless file: acceptance test. No server, no Internet, no writes into the collection.
const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const deps=path.resolve(process.env.HAMMER_DEPS||'C:/Polyana/_work/Ustye/Gear26/view/node_modules');
const {chromium}=require(path.join(deps,'playwright-core'));
const T=require(path.join(deps,'three'));
const folder=path.resolve(process.argv[2]), out=path.resolve(process.argv[3]);
const quick=process.argv.includes('--quick');
const full=process.argv.includes('--full');
const handoff=process.argv.includes('--handoff');
const bin=process.env.CHR_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe';
const expected=key=>{
  const file=key.startsWith('figure_')?'figure/'+key.slice(7):'items/'+key.slice(5).replace('_','/');
  const bytes=fs.readFileSync(path.join(folder,file+'.glb'));
  const doc=JSON.parse(bytes.toString('utf8',20,20+bytes.readUInt32LE(12)));
  let triangles=0;
  for(const node of doc.nodes)if(node.mesh!=null){
    for (const p of doc.meshes[node.mesh].primitives)triangles+=doc.accessors[p.indices??p.attributes.POSITION].count/3;
  }
  return triangles;
};

(async()=>{
  fs.mkdirSync(out,{recursive:true});
  const browser=await chromium.launch({executablePath:bin,headless:true,
    args:['--disable-background-networking','--mute-audio','--no-default-browser-check','--enable-unsafe-swiftshader']});
  const page=await browser.newPage({viewport:{width:1536,height:934},locale:'ru-RU',offline:true});
  const errors=[],warnings=[],tests=[],sizes=[],links=[];
  page.setDefaultTimeout(30000);
  page.on('pageerror',err=>{errors.push(err.message);console.log(String(err))});
  page.on('requestfailed',r=>{if(!r.failure()?.errorText.includes('ABORTED'))errors.push(r.url().slice(0,200))});
  page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
  page.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,240));
    else if(e.type()==='warning')warnings.push(e.text().slice(0,130))});
  const $=s=>page.locator(s);
  const check=async()=>{
    await page.waitForFunction(()=>document.querySelector('#view').getAttribute('aria-busy')==='false'||window.err,
      null, {timeout:30000});
    const data=await $('#view').evaluate(el=>({...el.dataset}));
    assert.notEqual(data.model,'error');
    const count=Number((await $('#triangles').textContent()).replace(/\D/g,''));
    assert.equal(count,expected(data.model),data.model);
    tests.push([data.model,data.saved,data.figure,count]);
    return data;
  };
  const click=async selector=>{await $(selector).click();return check()};
  const snap=async name=>{
    await page.evaluate(()=>Promise.all(Array.from(document.images).filter(im=>im.src&&!im.hidden).map(im=>im.decode())));
    await page.screenshot({path:path.join(out,name+'.png')});
    console.log('SHOT',name);
  };
  const cam=()=>$('#canvas').getAttribute('data-camera');
  const pickup=async()=>{
    const raw=await cam();
    const values=raw.split(',').map(Number);
    const box=await $('#canvas').boundingBox();
    const p=new T.Vector3(0,.132,0).sub(new T.Vector3().fromArray(values));
    p.applyQuaternion(new T.Quaternion().fromArray(values,3).invert());
    const x=box.x+box.width*.5+p.x*box.height/values[7];
    const y=box.y+box.height*.5-p.y*box.height/values[7];
    await page.mouse.click(x,y);
    const text=await $('#pieceInfo').textContent();
    assert.match(text,/Wood_(haft|grip)/);
    await page.mouse.click(x,y);
    assert.equal(await $('#piece').inputValue(),'-1');
  };
  const library=async()=>{
    const uri=await $('#identifier').getAttribute('href');
    const expected=await $('#identifier span').textContent();
    if(!/^DI-\d+@/.test(expected))return;
    assert.equal(uri,'../../Library/index.html#'+expected);
    if(!handoff)return;
    const view=page.context().waitForEvent('page');
    await $('#identifier').click();
    const tab=await view;
    try {
      await tab.locator('.inspector').waitFor({state:'visible',timeout:12000});
      assert.equal(new URL(tab.url()).hash,'#'+expected);
      assert.equal(await tab.locator('.version .id').textContent(),expected.split('@')[0]);
      assert.equal(await tab.locator('.version select').inputValue(),expected.split('@')[1]);
      links.push(expected);
    } finally {await tab.close()}
  };
  const pause=()=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(null)))));
  const drag=async(selector,x,y,options={})=>{
    const box=await $(selector).boundingBox();
    const a=box.x+box.width*.5,b=box.y+box.height*.52;
    await page.mouse.move(a,b);await page.mouse.down(options);
    await page.mouse.move(a+x,b+y,{steps:5});await page.mouse.up(options);
    await pause();
  };
  const revealTest=async()=>{
    await click('#remember');await click('#compare');await click('#wipe');await pause();
    const box=await $('#canvas').boundingBox();
    const crop=()=>page.screenshot({clip:{x:box.x+.25*box.width,y:box.y+.13*box.height,
      width:box.width*.50,height:box.height*.68}});
    await drag('#cut',.4*box.width,0);
    const before=await crop();
    await drag('#cut',-.8*box.width,0);
    const after=await crop();
    assert(before.equals(after),'Different middle pixels when revealing the identical model');
    await click('[data-finish=special]');
    const alternate=await crop();
    assert(!after.equals(alternate),'The second finish was not displayed');
    await drag('#cut',.8*box.width,0);
    assert(before.equals(await crop()),'Remembered model changed after switching B');
    await $('#cut').dblclick();await click('#side');await click('#compare');
    await click('[data-finish=steel]');
    console.log('REVEAL · same fixture equal, changed finish unequal, saved pixels restored');
  };
  try{
    await page.addInitScript(()=>{window.addEventListener('error',()=>{window.err=true})});
    await page.goto(pathToFileURL(path.join(folder,'index.html')).href);
    const initial=await check();
    assert.equal(await page.evaluate(()=>[...document.querySelectorAll('[id]')].map(e=>e.id).filter((x,i,a)=>a.indexOf(x)!==i).length),0);
    await snap('01-open');
    const first=await cam();
    const list=await $('.pick').evaluateAll(nodes=>nodes.map(el=>el.dataset.item));
    const available=await page.evaluate(()=>Object.keys(window.__hammers.figures));
    if(full&&list.length>1)await revealTest();
    await click('[data-stage=raw]');
    assert.equal(await cam(),first);
    await pickup();
    await click('#explode');
    assert.equal(await $('#rate').textContent(),'100%');
    await $('#piece').selectOption({index:1});
    await snap('02-explode');
    await click('#explode');
    await click('[data-stage=near]');
    assert.equal((await check()).model,initial.model);
    await click('#remember');
    await click('[data-finish=special]');
    if(list.length>1)await click('[data-item="'+list.find(x=>x!==initial.model.slice(5,-6))+'"]');
    const pair=await click('#compare');
    assert.equal(pair.saved,initial.model);
    await snap('03-compare');
    const swapped=await click('#swap');
    assert.equal(swapped.model,pair.saved);
    assert.equal(swapped.saved,pair.model);
    await click('#swap');
    await click('#wipe');await drag('#cut',-118,0);
    await snap('04-reveal');
    if(!quick){
      await drag('#canvas',108,39);
      const afterDrag=await cam();
      assert.notEqual(first,afterDrag);
      await drag('#canvas',75,4,{button:'right'});
      assert.notEqual(await cam(),afterDrag);
      await click('[data-stage=far]');await pause();
      const fixed=await cam();
      await click('[data-stage=near]');await pause();
      assert.equal(await cam(),fixed);
      await click('#closer');await pause();assert.notEqual(await cam(),fixed);
      await click('#reset');await pause();assert.equal(await cam(),first);
      await click('#compare');
      if(available.length===2){
        const held=await click('#held');
        assert.equal(held.figure,'figure_near');
        await snap('05-held');
        await click('[data-preset=grip]');await snap('06-grip');
        const grip=await cam();
        assert.equal((await click('[data-stage=far]')).figure,'figure_far');
        assert.equal(await cam(),grip);
        await click('[data-preset=head]');await snap('07-head');
        await click('[data-stage=raw]');await snap('08-bare');
        await click('[data-stage=near]');await click('#solo');
      }
      await click('#photo');assert(await $('#modal').isVisible());
      await snap('09-icon');await page.keyboard.press('Escape');
      await click('[data-finish=steel]');await click('#wire');await click('#light');await snap('10-wire');
      await click('#wire');await click('#light');
      await page.keyboard.press('KeyM');await check();
      await page.keyboard.press('ArrowRight');await check();
      await page.keyboard.press('Tab');await check();
      assert(await $('#comparison').isVisible());
      await page.keyboard.press('KeyV');await snap('11-shortcuts');
      await page.keyboard.press('Tab');await check();
      await page.keyboard.down('Space');await check();assert((await check()).saved);
      await page.keyboard.up('Space');await check();assert(!(await check()).saved);
      await page.keyboard.press('KeyH');await pause();assert(await $('#compact').isVisible());
      await page.keyboard.press('Escape');await pause();assert(await $('header').isVisible());
      assert.equal(await $('#field').getAttribute('href'),'field.html');
      if(full)for(const slug of list){
        await click('[data-item="'+slug+'"]');
        await library();
        for(const finish of ['steel','special']){
          await click('[data-finish='+finish+']');
          await click('[data-stage=far]');await click('[data-stage=near]');
        }
        await click('[data-stage=raw]');await click('#explode');await click('#explode');await click('[data-stage=near]');
        if(available.length===2){
          assert.equal((await click('#held')).figure,'figure_near');
          assert.equal((await click('[data-stage=far]')).figure,'figure_far');
          await click('[data-stage=near]');await click('#solo');
        }
      }
      await page.evaluate(()=>{for(const el of document.querySelectorAll('.pick'))el.click()});
      const latest=await check();
      assert(latest.model.startsWith('item_'+list.at(-1)+'_'));
      for (const [width,height] of [[1920,1080],[1366,768],[1280,720],[1024,768],[850,1024],[390,844]]){
        await page.setViewportSize({width,height});await pause();
        const measured=await page.evaluate(()=>[document.documentElement.scrollWidth,
          document.documentElement.scrollHeight,...['.shelf','.detail'].map(s=>{const el=document.querySelector(s);return el.scrollHeight-el.clientHeight})]);
        sizes.push([width,height,...measured]);
        assert(measured[0]<=width);
        if([1366,1024,390].includes(width))await snap('fit'+width);
      }
      if(handoff){
        await page.setViewportSize({width:1366,height:768});
        await page.locator('#field').click();
        await page.waitForURL(/\/field\.html(?:[?#].*)?$/);
        const back=page.locator('a[href="index.html"],a[href="./index.html"]').first();
        if(await back.count())await back.click();
        else await page.goBack();
        await page.waitForURL(/\/index\.html(?:[?#].*)?$/);
        await check();
      }
    }
    assert.deepEqual(errors,[]);
    const result={ok:true,items:list,tests,sizes,links,errors,warnings:[...new Set(warnings)]};
    fs.writeFileSync(path.join(out,'result.json'),JSON.stringify(result,null,2));
    console.log('PASS', tests.length,'checks', JSON.stringify(sizes),warnings.slice(0,2));
  } catch(e) {
    console.log('ERRORS',errors,warnings.slice(0,3));
    await page.screenshot({path:path.join(out,'failure.png')}).catch(()=>{});
    throw e;
  } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
