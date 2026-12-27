const {chromium}=require(process.env.PW_CORE||'playwright-core')
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url')
;(async()=>{
 const folder=path.resolve(process.argv[2]),opts=JSON.parse(process.argv[3])
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,
   args:['--mute-audio','--disable-background-networking','--enable-unsafe-swiftshader']})
 try{
  const p=await b.newPage()
  p.on('pageerror',e=>console.error(e));p.on('console',m=>{if(m.type()!=='log'||opts.log)console.log(m.text())})
  await p.route(/^https?:/,r=>r.abort())
  await p.goto(pathToFileURL(path.join(folder,opts.page||'index.html')).href)
  await p.evaluate(()=>ready)
  const data=await p.evaluate(o=>{
    const v=document.getElementById('view'),n=o.cols||4,ss=o.frames
    let d=document.createElement('canvas'),c=d.getContext('2d')
    const w=v.width=o.w||380,h=v.height=o.h||255
    d.width=w*n;d.height=h*Math.ceil(ss.length/n)
    c.font='bold 15px sans-serif';c.fillStyle='white'
    for(let [k,f] of ss.entries()){
      const i=Math.round((f+(o.offset||0))*(o.step||1))
      let a=o.axes?.[k]||[o.az??45,o.el??20]
      scene.draw(i,{cx:scene.cm[i*3],cy:o.cy??scene.cm[i*3+1]+.05,cz:scene.cm[i*3+2],az:a[0],el:a[1],width:o.width||2.85,clay:o.clay})
      const x=k%n*w,y=Math.floor(k/n)*h
      c.drawImage(v,x,y);c.fillText(String(f),x+10,y+20)
    }
    if(scene.gl.getError())throw Error('WebGL')
    return d.toDataURL('image/jpeg',.95)
  },opts)
  fs.writeFileSync(path.join(folder,(opts.name||'sheet')+'.jpg'),Buffer.from(data.split(',')[1],'base64'))
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})
