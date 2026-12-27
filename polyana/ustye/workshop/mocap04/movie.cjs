// Capture the same offline WebGL comparison and imported poses into a silent 30 fps movie.
const {chromium}=require(process.env.PW_CORE||'playwright-core')
const assert=require('node:assert/strict')
const {pathToFileURL}=require('node:url')
const fs=require('node:fs'),path=require('node:path')
const {spawn}=require('node:child_process'),{once}=require('node:events')
const root=path.resolve(process.argv[2]),preview=process.argv.includes('--preview')
const target=path.join(root,'Косоходы.mp4')
const shots=[
 ['F01','F01_Sweep','capture',-.82,.4,'Осыпник','Взмах лопатой','Сеть обучалась на случайных позах этой формы. Взмах оставался для проверки.'],
 ['F03','F03_Snatch','capture',-.58,.31,'Перевозчик','Захват ремня','Та же сеть. Три звена правой клешни получили собственные оси из нейтральной позы.'],
 ['F03','F03_Snatch','shape',-.24,.42,'Перевозчик','Без сети','Поиск начинается с неподвижной модели. Известны форма и цвет каждого звена.'],
 ['K01','K01_Ambush','final',-.72,.37,'Боевой Осыпник','Засада','В первой пробе подвели поджатые ноги. Здесь повороты сверены по снимкам.'],
 ['F03','F03_Sidestep','transfer',-.42,.49,'Перевозчик','Перенос шага','Справа движение с Осыпника F01. Кадры Перевозчика служат только для сравнения.']
]
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,
   args:['--disable-background-networking','--mute-audio','--enable-unsafe-swiftshader','--use-angle=swiftshader']})
 let ff,frames=0
 try{
  const p=await b.newPage({viewport:{width:1600,height:960}}),errors=[]
  p.on('pageerror',e=>errors.push(String(e)))
  p.on('request',r=>{if(!/^(file|data|blob):/.test(r.url()))errors.push(r.url())})
  await p.goto(pathToFileURL(path.join(root,'index.html')).href)
  assert.deepEqual(errors,[])
  await p.evaluate(()=>{
    $('space').style.width='1600px';$('space').style.height='544px';resize()
    const c=document.createElement('canvas');c.width=1600;c.height=900
    const g=c.getContext('2d',{alpha:false})
    function rect(x,y,w,h,col){g.fillStyle=col;g.fillRect(x,y,w,h)}
    function text(t,x,y,size,color='#f7efdf',weight=400,font='Segoe UI',align='left'){
      g.textAlign=align;g.font=weight+' '+size+'px "'+font+'"';g.fillStyle=color
      if(g.measureText(t).width>1515)throw Error('title too long '+t)
      g.fillText(t,x,y)
    }
    const a='#83d9cd',z='#f8c075',muted='#a3babd'
    function heading(k,title,sub){
      rect(0,0,1600,900,'#10191e')
      text('ДОЛЯ ИСКАТЕЛЯ     /     КОСОХОДЫ                                        MoCap 04',44,39,19,muted,600)
      text('0'+k+'    /    06',1556,39,20,muted,600,'Segoe UI','right')
      text(title,42,99,51,'#f7efdf',400,'Georgia')
      text(sub,1557,94,34,z,400,'Georgia','right')
    }
    function bar(t){rect(44,859,1512,4,'#32454c');rect(44,859,1512*t,4,z)}
    function exportFrame(){return c.toDataURL('image/jpeg',.98).split(',')[1]}
    window.movieFrame=(shot,i,f)=>{
      const [asset,label,choice,yw,el,title,subtitle,caption]=shot
      frame=f;paint=0;yaw=yw;tilt=el;mag=1
      render()
      heading(i+1,title+'  ·  '+asset,subtitle)
      text('Исходник',44,151,23,a,600);text(methods[choice],844,151,23,z,600)
      text(num(f/120)+' с',1556,151,22,muted,400,'Consolas','right')
      g.drawImage(scene,0,175);g.drawImage(over,0,175)
      text(caption,44,769,25)
      text('Отклонение конца клешни     '+mm(values.tip[frame]),44,820,24,z,600)
      text('Масштаб 1    ·    ¼ скорости',1556,820,22,muted,400,'Segoe UI','right')
      bar(f/(current.n-1));return exportFrame()
    }
    window.wanFrame=async ([f,edge,video])=>{
      heading(6,'Лопата  ·  Новый жест','Wan Fun Control 5B')
      const a1=new Image(),a2=new Image()
      a1.src=edge
      a2.src=video
      await Promise.all([a1.decode(),a2.decode()])
      rect(0,128,1600,305,'#090e11');rect(0,437,1600,305,'#232a33')
      g.drawImage(a1,370,135,864,288);g.drawImage(a2,370,445,864,288)
      text('Контур',44,258,32,a,600);text('33 кадра',44,300,23,muted)
      text('Генерация',44,582,32,z,600);text('Три ракурса',44,624,23,muted)
      text('Кадр '+f,1556,594,23,muted,400,'Consolas','right')
      text('Траектория уже задана в контурах. Проверяется точность её повторения.',44,812,28)
      bar(f/32);return exportFrame()
    }
  })
  if(!preview){
    assert(!fs.existsSync(target),'choose a fresh output')
    ff=spawn('ffmpeg',['-hide_banner','-loglevel','error','-n','-f','image2pipe','-framerate','30','-vcodec','mjpeg','-i','-',
        '-an','-vcodec','libx264','-preset','medium','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',target],
        {windowsHide:true,stdio:['pipe','ignore','inherit']})
  }
  async function send(s,i){
    const buf=Buffer.from(s,'base64')
    if(preview)fs.writeFileSync(path.join(root,'logs','still-'+i+'.jpg'),buf)
    else if(!ff.stdin.write(buf))await once(ff.stdin,'drain')
    frames++
  }
  for(const [i,shot] of shots.entries()){
    const n=await p.evaluate(([asset,name,m])=>{
      $('form').value=asset;selectForm();$('take').value=asset+'-'+name;selectTake()
      $('method').value=m;selectMethod();return current.n
    },shot)
    await p.waitForFunction(()=>pack[form]?.ready)
    for(let f=preview?Math.floor(n/2):0;f<n;f+=preview?n:1){
      await send(await p.evaluate(([s,i,t])=>window.movieFrame(s,i,t),[shot,i,f]),i)
    }
    console.log('SHOT',i,n,frames)
  }
  for(let f=preview?16:0;f<33;f+=preview?33:1){
    const data=(file,mime)=>'data:image/'+mime+';base64,'+fs.readFileSync(path.join(root,'view','wan',file+'.'+mime)).toString('base64')
    const pixels=await p.evaluate(t=>window.wanFrame(t),[f,data('edges-out-'+f,'png'),data('main-edge-out-'+f,'webp')])
    for(let i=0;i<(preview?1:5);i++)await send(pixels,5)
  }
  if(ff){
    const done=once(ff,'close');ff.stdin.end();assert.equal((await done)[0],0)
  }
  assert.deepEqual(errors,[])
  console.log('MOVIE_OK',frames)
 }finally{if(ff&&!ff.stdin.writableEnded)ff.stdin.end();await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})
