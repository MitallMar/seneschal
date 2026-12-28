const {chromium}=require('playwright-core')
const {pathToFileURL}=require('node:url')
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const [src,dest]=process.argv.slice(2)
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-background-networking','--enable-unsafe-swiftshader','--use-angle=swiftshader','--mute-audio']})
 try{
  fs.mkdirSync(dest)
  const p=await b.newPage({viewport:{width:1366,height:768}})
  p.setDefaultTimeout(9000)
  const errors=[]
  p.on('pageerror',e=>errors.push(String(e)))
  p.on('console',e=>{if(e.type()==='error')errors.push(e.text())})
  p.on('request',r=>{if(!/^(file|blob|data):/.test(r.url()))errors.push(r.url())})
  await p.goto(pathToFileURL(src).href)
  const shot=async n=>p.screenshot({path:path.join(dest,n+'.jpg'),quality:90})
  let total=0
  for(let i=0;i<4;i++){
    if(i)await p.locator('nav button').nth(i).click()
    await p.waitForFunction(k=>document.querySelector('canvas').dataset.key===k&&!document.querySelector('select').disabled,'K0'+(i+1))
    let res=await p.evaluate(()=>{
      const ui=document.querySelector('select'),bar=document.querySelector('input'),menu=document.querySelectorAll('nav button')
      const a=JSON.parse(document.querySelector('#data').textContent).find(k=>k.key===document.querySelector('canvas').dataset.key)
      const n=ui.options.length,m=new Set()
      for(let j=0;j<n;j++){
        ui.selectedIndex=j;ui.dispatchEvent(new Event('change'))
        for(const t of [.0,.41,1.]){
          bar.value=Number(bar.max)*t;bar.dispatchEvent(new Event('input'))
          const label=document.querySelector('canvas').dataset.role
          if(!a.moves[label])throw Error(label)
          const feet=Number(document.querySelector('#count').textContent.split(' ')[1])
          if(feet<4||feet>8)throw Error('feet')
          m.add(label)
        }
      }
      ui.selectedIndex=0;ui.dispatchEvent(new Event('change'))
      bar.value=Number(bar.max)*.48;bar.dispatchEvent(new Event('input'))
      return [n,m.size,document.documentElement.scrollWidth]
    })
    console.log(i,res);assert.equal(res[0],[26,25,24,23][i]);assert.equal(res[1],res[0]-6);assert(res[2]<=1366);total+=res[0]
    await p.waitForTimeout(140);await shot('key'+i)
    if(i===1){
      await p.click('#detail');await p.click('#wire');await p.click('#fire')
      await p.click('#forward');await shot('grip')
      await p.click('#reset');await p.click('#wire');await p.click('#fire')
    }
    await p.click('#play');const prev=await p.locator('input').inputValue()
    await p.waitForFunction(n=>Number(document.querySelector('input').value)>Number(n),prev)
    await p.click('#play')
  }
  console.log('WEB',total,errors.slice(0,3));assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})
