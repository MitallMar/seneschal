// Launch the standalone file exactly as a player would. PW_CORE and BROWSER_EXE
// may refer to a system installation, so this check does not need a web server.
const { chromium }=require(process.env.PW_CORE||'playwright-core')
const { pathToFileURL }=require('node:url')
const { resolve, join, dirname }=require('node:path')
const { mkdirSync }=require('node:fs')
const assert=require('node:assert/strict')
const [file,steps='',dims='1440x900']=process.argv.slice(2)
const location=resolve(file)
const output=join(dirname(location),'check')
const game=pathToFileURL(location).href
const size=str=>{const [width,height]=str.split('x').map(Number);return {width,height}}
const button=(p,a)=>p.locator('dialog[open]').count().then(n=>p.locator((n?'dialog[open] ':'#app ')+'[data-a="'+a+'"]').first())
async function visit(args={}){
  const browser=await chromium.launch({executablePath:process.env.BROWSER_EXE,headless:true})
  const context=await browser.newContext({viewport:size(dims),acceptDownloads:true,locale:'ru-RU',...args})
  const problems=[],exchanges=[]
  const page=await context.newPage()
  // Browser error recovery can turn an unclosed bold label into a wrapper for
  // a complete modal footer. Verify fragment nesting before Chromium normalizes.
  await page.addInitScript(()=>{
    const d=Object.getOwnPropertyDescriptor(Element.prototype,'innerHTML')
    const seen=new Set()
    Object.defineProperty(Element.prototype,'innerHTML',{...d,set(text){
      if(this.id==='app'||this.id==='dialog'){
        const open=[]
        for(const m of text.matchAll(/<(\/?)([a-z][\w-]*)(?:\s[^>]*?)?(\/?)>/gi)){
          const key=m[2].toLowerCase()
          if(m[3]||['path','input','img','br','hr','wbr','meta','link','source'].includes(key)&&!m[1]&&!text.includes('</'+key+'>'))continue
          if(m[1]){
            const a=open.pop()
            if(!a||a.key!==key){
              const near=text.slice((a?.i||0)-10,(a?.i||0)+120)
              if(!seen.has(near)){
                seen.add(near)
                console.error('Unclosed '+a?.key+' before '+m[0]+' in '+this.id+' near '+near)
              }
              break
            }
          }else open.push({key,i:m.index})
        }
      }
      d.set.call(this,text)
    }})
  })
  page.on('pageerror',err=>{problems.push(err.stack);console.error(err.message)})
  page.on('console',m=>{if(m.type()==='error'){problems.push(m.text());console.error(m.text())}})
  page.on('request',req=>{if(!/^(file|blob|data):/.test(req.url()))exchanges.push(req.url())})
  await context.setOffline(true)
  page.setDefaultTimeout(2200)
  async function check(note=''){
    const [wide,view]=await page.evaluate(()=>[document.documentElement.scrollWidth,innerWidth])
    assert(wide<=view+1,'Page width '+wide+' / '+view+' '+note)
    assert.deepEqual(problems,[],'Browser errors '+note)
    assert.deepEqual(exchanges,[],'External requests '+note)
  }
  async function click(key){
    const b=await button(page,key)
    if(key==='seal')await page.waitForTimeout(300)
    await b.click()
    await check(key)
  }
  async function read(){return (await page.locator('dialog[open],body:not(.dialog-visible) #app').first().innerText()).slice(0,2000)}
  async function shot(name,full=false){
    assert(/^[a-z0-9_-]+$/i.test(name),'Plain file name needed')
    mkdirSync(output,{recursive:true})
    await page.waitForTimeout(250)
    await page.mouse.move(0,0)
    await page.screenshot({path:join(output,name+'.jpg'),quality:91,fullPage:full,animations:'disabled'})
    const info=await page.evaluate(()=>({
      page:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],
      over:[...document.querySelectorAll('button,.paper,.pane-body,div.metric,.fact,.options,.rowbtn,.roster')]
        .filter(x=>x.offsetWidth&&x.scrollWidth>x.clientWidth+3).map(x=>[x.className,x.dataset.a,x.scrollWidth-x.clientWidth]).slice(0,8)
    }))
    console.log(name,JSON.stringify(info))
  }
  async function start(){
    await click('setup');await click('new')
    if(await page.locator('dialog[open]').count())await click('dismiss')
  }
  await page.goto(game)
  await page.locator('.front').waitFor()
  return {browser,context,page,click,check,read,shot,start,exchanges,problems}
}
module.exports={visit,button,game,size}
async function inspect(){
  const {browser,page,click,check,read,shot,start}=await visit()
  try{
    await check('Launch')
    for(const a of steps.split(' ').filter(Boolean)){
      if(a.startsWith('@'))await shot(a.slice(1))
      else if(a.startsWith('+'))await shot(a.slice(1),true)
      else if(a.startsWith('='))await page.setViewportSize(size(a.slice(1)))
      else if(a.startsWith('!'))await page.keyboard.press(a.slice(1))
      else if(a==='print')console.log(await read())
      else if(a==='hint')console.log(await page.locator('#hint').textContent())
      else if(a==='start')await start()
      else if(a==='reload')await page.reload()
      else await click(a)
    }
    await check('Done')
  }catch(error){console.error((await read()).slice(-660));throw error}
  finally{await browser.close()}
}
if(require.main===module)inspect().catch(e=>{console.error(e);process.exitCode=1})
