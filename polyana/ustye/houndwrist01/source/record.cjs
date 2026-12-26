const {chromium}=require(process.env.PW_CORE||'playwright-core')
const {spawn}=require('node:child_process'),{once}=require('node:events')
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url')
const root=path.dirname(__dirname)
const line=process.argv.includes('--line')
const file=path.join(root,line?'Запястье.mp4':'Лапа.mp4')
const check=require('node:assert/strict')
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,
   args:['--disable-background-networking','--mute-audio','--enable-unsafe-swiftshader']})
 try{
  const p=await b.newPage({viewport:{width:1250,height:840}})
  const errors=[]
  p.on('pageerror',e=>errors.push(String(e)))
  await p.goto(pathToFileURL(path.join(root,line?'line.html':'index.html')).href)
  await p.addScriptTag({path:path.join(__dirname,line?'line_film.js':'film.js')})
  const n=await p.evaluate(()=>window.totalFrames)
  const frame=async(i,png)=>Buffer.from((await p.evaluate(([i,png])=>window.frameAt(i,png),[i,png])).split(',')[1],'base64')
  for(const [id,title] of line?[[0,'Угол12'],[180,'Верх12'],[252,'Локоть12'],[420,'Сравнение6'],[640,'Исходная12']]:[[0,'Ракурс'],[119,'Профиль'],[258,'Целиком'],[687,'Левая']]){
    fs.writeFileSync(path.join(root,title+'.png'),await frame(id,true))
  }
  check.equal(errors.length,0)
  check.ok(n>600&&!fs.existsSync(file))
  const ff=spawn('ffmpeg',['-hide_banner','-loglevel','error','-n','-threads','2','-f','image2pipe','-framerate','30','-vcodec','mjpeg','-i','-',
      '-an','-vf','scale=out_color_matrix=bt709:in_range=pc:out_range=tv,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
      '-c:v','libx264','-threads','3','-preset','fast','-crf','15','-movflags','+faststart',file],{windowsHide:true,stdio:['pipe','ignore','pipe']})
  const exited=once(ff,'close')
  let msg=''
  ff.stderr.on('data',s=>msg+=s)
  try{
   for(let i=0;i<n;i++){
     if(!ff.stdin.write(await frame(i,false)))await once(ff.stdin,'drain')
     if(i%240===0)console.log(i,n)
   }
  }finally{ff.stdin.end()}
  const [code]=await exited
  check.equal(code,0,msg);check.equal(msg,'');check.deepEqual(errors,[])
  const result={frames:n,seconds:n/30,width:1920,height:1080,version:b.version(),errors}
  fs.writeFileSync(path.join(root,'review',line?'line_film.json':'film.json'),JSON.stringify(result,null,2))
  console.log(result)
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})
