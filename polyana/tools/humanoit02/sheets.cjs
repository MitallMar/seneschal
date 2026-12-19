// Contact sheets from real Blender views. Local files only.
const fs=require('node:fs'),path=require('node:path')
const {pathToFileURL}=require('node:url')
const lab=path.resolve(process.argv[2])
const requireTools=require('node:module').createRequire(path.join(lab,'..','Humanoit01','src','package.json'))
const {chromium}=requireTools('playwright-core')
const cast=require('./residents.json')
const out=path.join(lab,'evidence')
const colors=['416f5b','8e4f33','706b36','354e66','ae4f30','743958','625933','a56231','365773','92503d']
async function sheet(page,view){
  const faces=view==='face', cards=cast.map(({id,name,role},i)=>{
    const image=pathToFileURL(path.join(lab,'finished','proof',id+'-'+view+'.png')).href
    return '<figure style="--ink:#'+colors[i]+'"><div><img src="'+image+'"></div><figcaption><em>'+id.slice(1,3)+'</em><strong>'+name+'</strong><span>'+role+'</span></figcaption></figure>'
  }).join('')
  const html=`<!doctype html><html lang="ru"><meta charset="utf-8"><style>
    *{box-sizing:border-box}body{margin:0;background:#f4efe4;color:#292b26;font-family:Georgia,serif;width:1680px;padding:38px 58px 25px}
    header{display:flex;align-items:center;padding-bottom:24px;justify-content:space-between}
    h1{font-weight:normal;font-size:53px;letter-spacing:-1.3px;margin:0}
    label,footer,em,span{font:500 16px 'Segoe UI',sans-serif}
    label{letter-spacing:4.7px;font-size:17px;font-weight:650;color:#786344}
    section{display:grid;grid-template-columns:repeat(5,1fr);gap:20px 15px}
    figure{margin:0;position:relative;background:#e6e1d4}
    figure div{height:${faces?295:486}px;position:relative;overflow:hidden;isolation:isolate;
       background:radial-gradient(ellipse at 42% 42%,#faf6e9 0%,#e6e1d5 67%,#d1caba 108%)}
    figure div:before{content:'';position:absolute;inset:auto 12% 1.4%;height:4.7%;border-radius:100%;
      background:radial-gradient(ellipse,rgba(74,54,30,.27),transparent 72%);display:${faces?'none':'block'}}
    img{height:${faces?'106%':'102%'};display:block;position:absolute;left:50%;bottom:${faces?'0':'-0.8%'};transform:translateX(-50%);filter:drop-shadow(3px 4px 5px #69471920)}
    figcaption{height:81px;background:#fffcf4;position:relative;border-bottom:3px solid var(--ink);padding:10px 24px}
    strong{font:normal 30px Georgia}span{font-size:17px;display:block;color:#605e52}
    em{position:absolute;right:20px;top:24px;font:italic 24px Georgia;color:var(--ink)}
    footer{display:flex;justify-content:space-between;align-items:center;padding-top:21px;font-size:16px;letter-spacing:.8px;color:#6b6557}
  </style><body><header><h1>${faces?'Лица горожан':'Горожане Сенешаля'}</h1><label>СЕНЕШАЛЬ &nbsp; / &nbsp; ИССЛЕДОВАНИЕ &nbsp; 02</label></header>
  <section>${cards}</section>
  <footer><div>Humanoit &nbsp;·&nbsp; Blender 5.2 &nbsp;·&nbsp; Cycles</div><div>${faces?'Портреты':'Общий масштаб'} &nbsp; / &nbsp; Десять игровых моделей</div></footer></body></html>`
  await page.goto(pathToFileURL(path.join(lab,'finished','proof',cast[0].id+'.json')).href)
  await page.setContent(html)
  await page.evaluate(async()=>{await Promise.all([...document.images].map(e=>e.decode()));await document.fonts.ready})
  await page.locator('body').screenshot({path:path.join(out,'Town-'+view+'.jpg'),quality:96})
}
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
 try{
   const p=await b.newPage({viewport:{width:1680,height:910}})
   for(const v of ['full','face'])await sheet(p,v)
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
