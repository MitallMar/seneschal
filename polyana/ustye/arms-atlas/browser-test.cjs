// Браузерная приёмка готовой выдачи. Параметр --poster обновляет два сводных листа.
const {chromium}=require('playwright-core');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {execFileSync}=require('node:child_process');

const file=path.resolve(process.argv[2]||'index.html');
const url=pathToFileURL(file).href,work=path.dirname(file);
const dest=name=>path.join(work,name);
function python(args){
  const txt=execFileSync(process.env.PYTHON||'python',['-I','-B','-X','utf8',path.join(__dirname,'atlas.py'),...args],{encoding:'utf8'});
  return txt.trim().split('\n').filter(Boolean).map(s=>JSON.parse(s));
}
(async()=>{
  const browser=await chromium.launch({channel:process.env.CHROME_CHANNEL||'chrome',headless:true});
  const p=await browser.newPage({viewport:{width:1366,height:800},deviceScaleFactor:1});
  p.setDefaultTimeout(7500);
  const errors=[];
  p.on('pageerror',err=>errors.push(err.message));
  p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,200))});
  p.on('request',req=>{if(req.url().startsWith('http'))errors.push('Внешняя загрузка '+req.url())});
  const go=async s=>{await p.goto(url+'#'+s);await p.waitForFunction(h=>location.hash==='#'+h&&last===href({card:'',pic:''},parse()),s)};
  const see=async q=>p.waitForSelector(q);
  const click=async q=>p.locator(q).first().click();
  const word=async q=>p.locator(q).first().textContent();
  const stateIs=async data=>p.waitForFunction(a=>Object.entries(a).every(([k,v])=>state[k]===v),data);
  const ensureWidth=async title=>{
    const over=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
    assert.ok(over<2,title+' вышел за край на '+over);
  };
  try{
    await p.goto(url);
    await see('.pawn');
    assert.equal(await p.locator('.pawn').count(),6);
    await click('.pawn[data-value=beard]');
    assert.match(await word('.focus h2'),/Бородатый/);
    await click('.focus .next');
    await click('.focus .image');
    await see('dialog[open]');
    assert.equal(await p.locator('dialog .frame').getAttribute('data-at'),'1');
    assert.equal(await p.locator('dialog .ref p').first().isVisible(),false);
    await click('dialog summary');
    assert.ok((await word('dialog .ref')).includes('2015.550'));
    await p.keyboard.press('ArrowRight');
    assert.equal(await p.locator('dialog .frame').getAttribute('data-at'),'2');
    await click('dialog [data-act=pin]');
    await p.keyboard.press('Escape');
    await p.waitForSelector('dialog',{state:'hidden'});
    await click('[data-switch=mono]');await see('.figstrip.mono');
    await click('[data-switch=blind]');await see('.hidewords');
    assert.equal(await p.locator('.focus').isVisible(),false);
    await click('[data-act=reveal]');await see('.focus');
    await click('[data-key=large][data-value="1"]');await see('.figstrip.large');
    assert.ok(Math.abs((await p.locator('.man').first().boundingBox()).height-223.5)<.2);
    await go('view=figure&sheet=shields');
    await click('.pawn[data-value=targe]');
    assert.equal(await p.locator('#focus .frame').getAttribute('data-id'),'M24961');
    await click('.pawn[data-value=small]');
    assert.equal(await p.locator('#focus .frame').getAttribute('data-id'),'M34132');
    await go('view=figure&sheet=oval&pick=oval');
    assert.match(await word('.focus h2'),/Дура/);
    assert.equal((await p.locator('.man').first().boundingBox()).height,149);
    await click('[data-act=pin]');
    await click('.hold a');await see('.compare');
    assert.equal(await p.locator('.compare .item').count(),2);
    const cmpUrl=p.url();
    await p.reload();await see('.compare');
    assert.equal(cmpUrl,p.url());
    await click('.compare [data-act=pin]');await stateIs({ids:'Y551'});
    await click('[data-act=clear]');await see('.empty');
    await go('view=sheet&sheet=shields');
    await click('[data-key=side][data-value="1"]');
    await stateIs({side:'1'});
    assert.equal(await p.locator('.frame[data-id=M34132]').getAttribute('data-at'),'1');
    await click('button[data-act=six]');await see('.compare');
    assert.equal(await p.locator('.compare .item').count(),6);
    const download=p.waitForEvent('download');await click('[data-act=export]');
    const tmp=await (await download).path();
    const picked=JSON.parse(fs.readFileSync(tmp,'utf8')).cards;
    assert.deepEqual(picked.map(c=>c.id),python(['sheet','shields','--format','full']).map(c=>c.id));
    await click('[data-act=clear]');await see('.empty');
    await go('view=catalog');
    await p.fill('#query','фигурный топор');
    assert.ok((await word('#matches')).startsWith('3 '));
    await click('aside a[href*="type="]:has-text("Топоры")');
    await stateIs({type:'Топоры',q:'фигурный топор'});
    await p.fill('#query','');
    await p.selectOption('[data-filter=era]','5');await stateIs({era:'5'});
    await p.selectOption('[data-filter=region]','e');await stateIs({region:'e'});
    await p.selectOption('[data-filter=use]','рубка');await stateIs({use:'рубка'});
    const found=await p.locator('#results .frame').evaluateAll(a=>a.map(v=>v.dataset.id));
    assert.deepEqual(found,python(['find','--type','Топоры','--era','5','--region','e','--use','рубка','--format','full']).map(c=>c.id));
    assert.ok(found.length);
    await p.fill('#query','!!!неттакойвещи!!!');await see('.empty');
    await click('#results > div > a');await stateIs({view:'catalog'});
    await see('[data-act=more]');
    await click('[data-act=more]');assert.equal(await p.locator('.item').count(),60);
    await go('view=ledger');await p.fill('#query','EQ02');await click('tbody a');
    await stateIs({code:'EQ02'});assert.match(await word('main h1'),/Лёгкий/);
    await click('main .item button.image');await see('dialog[open]');
    await p.reload();await see('dialog[open]');
    await click('dialog .round');await p.waitForSelector('dialog',{state:'hidden'});
    await go('view=sheet&sheet=set');
    await p.locator('.frame[data-id="C95824"] button.image').click();
    await see('dialog');await click('dialog summary');
    await click('dialog [data-value=C95827]');await stateIs({card:'C95827'});
    await p.keyboard.press('Escape');await p.waitForSelector('dialog',{state:'hidden'});
    await click('[data-act=about]');await see('.guide');await p.keyboard.press('Escape');
    const data=await p.evaluate(async()=>{
      const photos=cards.flatMap(c=>c.source.photos||[]);
      const errors=[];
      for(let i=0;i<photos.length;i+=12)await Promise.all(photos.slice(i,i+12).map(async v=>{
        const el=new Image();el.src=imageUrl(v);
        try{await el.decode();if(el.naturalWidth<50||el.naturalHeight<50)errors.push(v.file)}catch{errors.push(v.file)}
      }));
      for(const c of cards){
        const root=document.createElement('div');root.innerHTML=frame(c)+cardsInfo(c)+refs(c,0);
        if(root.innerHTML.includes('undefined')||!root.querySelector('img,svg')||!root.querySelector('.ref a'))errors.push(c.id);
      }
      const filters={era:Object.keys(sec.eras),region:Object.keys(sec.areas),type:allTypes,slot:Object.keys(DB.slots),level:Object.keys(sec.levels),use:uses,code:DB.mapping.map(r=>r.code)};
      let checks=0;
      for(let [k,values] of Object.entries(filters)){
        for(let v of values){
          const matched=cards.filter(c=>queryMatch(c,{[k]:v})).map(c=>c.id);
          const again=cards.filter(c=>queryMatch(c,{[k]:v})).map(c=>c.id);
          const expected=k==='code'? DB.mapping.find(x=>x.code===v).ids:k==='slot'?DB.slots[v]:
            cards.filter(c=>k==='type'||k==='level'?c[k]===v:c[k].some(z=>z.replace('?','')===v)).map(c=>c.id);
          if(matched.join()!==again.join()||expected.join()!==matched.join())errors.push([k,v]);
          checks++;
        }
      }
      for(const sheet of sheets){
        const before=state;state={view:'sheet',sheet:sheet.slug,side:'1'};
        const root=document.createElement('div');root.innerHTML=sheetPage();state=before;
        if(root.querySelectorAll('.item').length!==sheet.items.length||root.innerHTML.includes('undefined'))errors.push(sheet.slug);
      }
      return {cards:cards.length,photos:photos.length,diagrams:cards.filter(c=>c.diagram).length,sheets:sheets.length,checks,errors};
    });
    assert.deepEqual(data.errors,[]);
    const tests=[
      [{type:'Щиты',q:'овальный'},['овальный','--type','Щиты']],
      [{q:'фигурный топор'},['фигурный','топор']],
      [{type:'Арбалеты',region:'e',use:'состязание'},['--type','Арбалеты','--region','e','--use','состязание']],
      [{type:'Комплекты',use:'верхом',era:'5'},['--type','Комплекты','--use','верхом','--era','5']],
      [{slot:'Бёдра'},['--slot','Бёдра']],
      [{code:'E05'},['--code','E05']],
      [{q:'хундсгугель'},['хундсгугель']],
      [{q:'скатк'},['скатк']],
      [{q:'трофей'},['трофей']],
      [{q:'фальката'},['фальката']]
    ];
    for(const [a,args] of tests){
      const ids=await p.evaluate(a=>cards.filter(c=>queryMatch(c,a)).map(c=>c.id),a);
      const ref=python(['find',...args,'--limit','0','--format','brief']).map(c=>c.id);
      assert.deepEqual(ids,ref);assert.ok(ids.length,JSON.stringify(a));
    }
    const routes=['view=figure&wall=1','view=figure&sheet=pole','view=figure&sheet=cross&large=1','view=sheet&sheet=oval','view=catalog&type='+encodeURIComponent('Щиты'),'view=ledger','view=compare&ids=M23333,M694438,C95824','view=figure&card=Y551'];
    for(let width of [1440,1024,802,390,360]){
      await p.setViewportSize({width,height:850});
      for(let route of routes){await go(route);await ensureWidth(width+' · '+route)}
    }
    await p.setViewportSize({width:1320,height:950});
    await go('view=figure&wall=1');await see('.wall');
    const silhouettes=await p.locator('.wall .man').count();
    assert.equal(silhouettes,72);
    assert.equal(await p.locator('.wall [aria-label="Тарч"] svg').innerHTML(),await p.locator('.wall [aria-label="Дхал"] svg').innerHTML());
    const figuresOK=await p.evaluate(()=>[...document.querySelectorAll('.wall .man')].every(el=>{
      const b=el.getBBox();return b.x>=0&&b.y>=0&&b.x+b.width<=122&&b.y+b.height<=149;
    }));
    assert.ok(figuresOK,'Границы рисунка на фигуре');
    if(process.argv.includes('--poster')){
      await p.evaluate(()=>{document.querySelector('header').hidden=true;document.querySelector('.wall').classList.add('static');
        document.querySelector('.wallinfo').textContent='Высота человека без головного убора 100 px · условные эскизы для сравнения формы. Исторические примеры смотри в атласе.';});
      await p.screenshot({path:dest('Силуэты.png'),fullPage:true});
      await p.evaluate(()=>document.querySelectorAll('.wall .figstrip').forEach(el=>el.classList.add('mono')));
      await p.screenshot({path:dest('Контуры.png'),fullPage:true});
    }
    assert.deepEqual(errors.slice(0,4),[]);
    console.log(JSON.stringify({...data,scenarios:tests.length,silhouettes,layouts:routes.length*5,browser:browser.version()}));
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
