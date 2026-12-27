/* Capture original 3D poses, never a screen recording of live playback.
   Each shot is sampled by its exact timeline, independently of capture speed. */
const {chromium}=require(process.env.PW_CORE||'playwright-core')
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url')
const {spawn}=require('node:child_process'),{once}=require('node:events')
const dir=path.resolve(process.argv[2]),dest=path.resolve(process.argv[3])
const preview=process.argv.includes('--preview')
async function run(){
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,
   args:['--mute-audio','--disable-background-networking','--enable-unsafe-swiftshader']})
 let ff,closed
 try{
  let errors=[]
  const page=await browser.newPage({viewport:{width:1920,height:1080}})
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(m.type()=='error')errors.push(m.text())})
  await page.route(/^https?:/,r=>r.abort())
  await page.goto(pathToFileURL(path.join(dir,'studio.html')).href)
  const sequence=await page.evaluate(async preview=>{
    await ready
    const c=document.createElement('canvas'),ctx=c.getContext('2d',{alpha:false})
    view.width=c.width=1920;view.height=c.height=1080
    const scale=Math.max(take.height/.81,modelData.form.dimensions[2]/2.25),N=take.frames-1,begin=take.regions[1].start
    const NAME=modelData.form.form
    const dash=take.regions.some(x=>x.name==='spring')
    const shots=dash?[
     {az:-35,el:17,cy:.57,width:3.85,chase:.55,speed:1,lines:true,from:0,tag:'С бока в бег'},
     {az:57,el:12,cy:.57,width:3.52,chase:.55,speed:.5,lines:true,from:begin-48,tag:'Подъём и разгон'},
     {az:-84,el:9,cy:.60,width:3.67,chase:.48,speed:1,lines:true,from:0,tag:'Вид слева'}
    ]:[
     {az:28,el:17,cy:.57,width:3.85,chase:.22,speed:1,lines:false,from:0,tag:'Вся связка'},
     {az:-58,el:14,cy:.54,width:3.22,chase:.68,speed:.5,lines:true,from:begin-48,tag:'Толчок и перекат'},
     {az:5,el:9,cy:.53,width:3.53,chase:.15,speed:1,lines:true,from:0,tag:'Вид спереди'}
    ]
    const first=scene.cm[0],last=scene.cm[N*3],mid=(first+last)/2
    const labels={Hound:'Гончая',Matron:'Матёрая',Flanker:'Обходчица'}
    const half=take.hz*.24
    function lead(i,dim=0){
      let sum=0,n=0
      for(let k=-48;k<=48;k+=4){
        let t=Math.max(0,Math.min(N,i+k)),w=1-Math.abs(k)/52
        sum+=scene.cm[t*3+dim]*w;n+=w
      }
      return sum/n
    }
    function text(s,x,y,font,color,align='left'){
      ctx.font=font;ctx.textAlign=align;ctx.fillStyle=color;ctx.fillText(s,x,y)
    }
    window.capture=([j,i])=>{
      let shot=shots[j]
      scene.draw(i,{...shot,cx:mid*(1-shot.chase)+lead(i)*shot.chase,cy:shot.cy*take.height/.81,cz:dash?lead(i,2):(NAME==="Flanker"?.045:-.05)*scale,
                   width:shot.width*scale})
      ctx.drawImage(view,0,0)
      let shade=ctx.createLinearGradient(0,0,0,1080)
      for(let [v,k] of [[0,.66],[.22,0],[.72,0],[1,.81]])shade.addColorStop(v,'rgba(7,14,20,'+k+')')
      ctx.fillStyle=shade;ctx.fillRect(0,0,c.width,c.height)
      const white='#fbfaf3',gold='#ffd284',muted='#c5d2d7'
      ctx.letterSpacing='3.7px'
      text('КИНЕМАТИКА  2.0',61,64,'600 20px Segoe UI',gold)
      ctx.letterSpacing='0px'
      text(labels[NAME],59,120,'46px Georgia',white)
      text('0'+(j+1)+'   /   03',1859,65,'500 22px Consolas',muted,'right')
      text(shot.speed===1?'1×':'0,5×',1859,122,'600 42px Segoe UI',white,'right')
      let phase=take.events.filter(r=>r[0]<=i).at(-1)
      text(phase[1],61,1004,'600 33px Segoe UI',white)
      text(shot.tag,1859,1004,'28px Segoe UI',muted,'right')
      let start=shot.from,w=1798
      ctx.fillStyle='#92a6ac72';ctx.fillRect(61,1034,w,3)
      ctx.fillStyle=gold;ctx.fillRect(61,1033,w*(i-start)/(N-start),5)
      for(let r of take.events){
        if(r[0]<start)continue
        ctx.fillStyle=r[0]<=i?gold:muted
        ctx.fillRect(60+Math.round(w*(r[0]-start)/(N-start)),1030,2,11)
      }
      if(scene.gl.getError())throw Error('WebGL')
      return c.toDataURL('image/jpeg',.965).split(',')[1]
    }
    let frames=[]
    shots.forEach((s,j)=>{
      if(preview){
        for(let k of [0,.28,.46,.54,.67,.75,.9,1])frames.push([j,Math.round(k*N)])
      }else{
        let pause=j===1?10:21
        for(let k=0;k<pause;k++)frames.push([j,s.from])
        for(let i=s.from;i<N;i+=s.speed*4)frames.push([j,i])
        for(let k=0;k<32;k++)frames.push([j,N])
      }
    })
    return frames
  },preview)
  if(preview)fs.mkdirSync(dest,{recursive:true})
  else {
    if(fs.existsSync(dest))throw Error('Choose a new file')
    ff=spawn('ffmpeg',['-hide_banner','-loglevel','error','-n','-f','image2pipe','-framerate','60','-vcodec','mjpeg','-i','pipe:0',
      '-an','-vcodec','libx264','-preset','fast','-threads','5','-crf','15','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
      '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',dest],
      {windowsHide:true,stdio:['pipe','ignore','inherit']})
    closed=once(ff,'exit')
  }
  for(const [k,item] of sequence.entries()){
    if(errors.length)throw Error(errors.join('\n'))
    const bytes=Buffer.from(await page.evaluate(item=>capture(item),item),'base64')
    if(preview)fs.writeFileSync(path.join(dest,String(k).padStart(2,'0')+'.jpg'),bytes)
    else if(!ff.stdin.write(bytes))await once(ff.stdin,'drain')
  }
  if(ff){
    ff.stdin.end()
    let [code]=await closed
    if(code!==0)throw Error('ffmpeg '+code)
  }
  console.log('FILM_OK',sequence.length)
 }finally{
  if(ff&&!ff.stdin.writableEnded)ff.stdin.end()
  await browser.close()
 }
}
run().catch(e=>{console.error(e);process.exitCode=1})
