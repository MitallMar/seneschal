'use strict'
const $=s=>document.getElementById(s)
const view=$('view'), paper=$('overlay'), field=$('field')
const labels={FL:'Пер. Л',FR:'Пер. П',HL:'Зад. Л',HR:'Зад. П'}
const groups={Chest:'оплечье',Pelvis:'таз',Lumbar:'поясница',Ribs:'рёбра',Arm:'плечо',Radius:'предплечье',Thigh:'бедро',Shin:'голень',Tarsus:'плюсна',Carpus:'запястье',PawF:'передняя лапа',PawH:'задняя лапа'}
const legs=Object.keys(labels)
const num=(x,d=1)=>Number(x).toFixed(d).replace('.',',').replace('-','−')
const mm=x=>num(x,2)+' мм'
const scene=new Theatre(view)
const ink=paper.getContext('2d')
let actor,d,form,shot,idx=0,mode='model',rate=1,playing=false,repeat=true,baseTime=0,origin=0
let az=28,el=17,zoom=1,tx=0,ty=0,w,h,scale,current,refresh=true,locked=true,busy=false
const actions=new Map()
function load(file){
  return new Promise((resolve,reject)=>{
    const el=document.createElement('script')
    el.src=file;el.onload=()=>{el.remove();resolve()};el.onerror=()=>reject(Error(file))
    document.head.append(el)
  })
}
function error(e){
  $('notice').textContent='Ошибка просмотра. '+e.message
  $('notice').hidden=false
  console.error(e)
}
function btn(parent,title,fn){
  const el=document.createElement('button')
  el.textContent=title;el.addEventListener('click',fn);$(parent).appendChild(el)
  return el
}
function rail(id,sel){
  for(const a of $(id).querySelectorAll('button'))a.setAttribute('aria-pressed',String(a===sel))
}
async function select(item,action=0,autoplay=true){
  if(busy)return
  busy=true;locked=true;playing=false
  $('notice').hidden=false
  try{
    if(item!==actor){
      await load(item.path+'/model.js')
      actor=item;form=modelData.form
    }
    shot=item.takes[action]
    await load(item.path+'/'+shot.file)
    d=window.take
    if(d.form!==form.form)throw Error('Разные формы в описании и движении')
    if(scene.textures)scene.release()
    await scene.load(modelData,d)
    current=action
    document.title=item.label+' · Кинематика 2.0'
    view.setAttribute('aria-label',item.label+' · '+shot.label)
    rail('forms',actions.get(item))
    $('film').href=shot.video||item.video||''
    $('film').hidden=!(shot.video||item.video)
    $('motionPick').replaceChildren()
    if(item.takes.length>1){
      let menu=document.createElement('select')
      menu.setAttribute('aria-label','Действие')
      item.takes.forEach((take,i)=>menu.add(new Option(take.label,i)))
      menu.value=action
      menu.onchange=()=>select(item,Number(menu.value),true).catch(error)
      $('motionPick').appendChild(menu)
    }
    $('source').textContent=form.id+' · опыт'
    $('clip').textContent=shot.label
    $('actor').textContent=item.label
    $('size').textContent=num(form.dimensions[2],2)+' м в длину'
    $('scrub').max=d.frames-1
    $('frame').max=(d.frames-1)/4
    $('story').textContent=shot.note
    $('facts').textContent='60 кадров/с  ·  '+d.frames+' отсчётов при 240 Гц  ·  '+d.audit.triangles.toLocaleString('ru')+' треугольников'
    populate()
    reset()
    locked=false;busy=false;$('notice').hidden=true
    seek(0,false)
    if(autoplay)play(true)
  }finally{busy=false}
}
function populate(){
  $('legs').replaceChildren()
  legs.forEach(k=>{
    let tr=$('legs').insertRow()
    tr.insertCell().textContent=labels[k]
    for(let i=0;i<3;i++)tr.insertCell()
  })
  let offset=d.regions.find(x=>x.name===shot.test)?.start||0
  let a=d.audit
  $('peaks').replaceChildren()
  function jump(label,value,i){
    let el=btn('peaks',label,()=>seek(i))
    let tag=document.createElement('span')
    tag.textContent=value+'  ›'
    el.appendChild(tag)
    el.title='Открыть кадр '+num(i/4,2)
  }
  if(shot.test==='recover'){
    jump('Спина · два участка',a.inverted.both+' из '+a.inverted.samples,offset+Math.round((a.inverted.ticks[0]+a.inverted.ticks[1])/2))
    jump('Сдвиг лапы · '+labels[a.locks[1].slice(0,2)],mm(a.locks[0]),offset+a.locks[2])
    jump('Заход в пол',mm(-a.ground_min_mm),offset+a.low_tick)
    jump('Просвет над полом',mm(a.ground_max_mm),offset+a.high_tick)
    jump('Начало подъёма','по опорам',offset+a.windows.FL[0].first)
  }else if(shot.test==='spring'){
    const launch=d.regions.find(x=>x.name==='launch')
    const run=d.regions.find(x=>x.name==='run')
    jump('Упор правой лапой','на полу',offset+a.windows.FR[0].first)
    jump('Сдвиг лапы · '+labels[a.locks[1].slice(0,2)],mm(a.locks[0]),offset+a.locks[2])
    jump('Заход в пол',mm(-a.ground_min_mm),offset+a.low_tick)
    jump('Переход в разгон','кадр 7',launch.start)
    jump('Первый цикл бега',num(run.start/240,2)+' с',run.start)
  }else{
    for(let j of shot.jumps||[])jump(...j)
  }
  markers()
}
function markers(){
  if(!d)return
  let div=$('markers')
  div.replaceChildren()
  let prev=-200
  const names={'Падение':'Падение','Толчок задней лапой':'Толчок','Перекат через спину':'Спина',
    'Подбор лап':'Лапы','Подъём груди':'Подъём','Стойка':'Стойка','Разгон':'Разгон','Бег':'Бег',
    'С правого бока':'С бока','Выход в присед':'Присед'}
  for(let [i,name] of d.events){
    if(!names[name])continue
    let pos=i/(d.frames-1)
    let x=pos*$('timeline').clientWidth
    if(prev+(w<500?48:60)>x||x>$('timeline').clientWidth-15)continue
    let button=btn('markers',names[name],()=>seek(i))
    button.title=name;button.dataset.tick=i;button.style.left=pos*100+'%'
    if(!i){button.style.transform='none';button.style.paddingLeft='0'}
    prev=x
  }
}
function resize(){
  scale=Math.min(devicePixelRatio||1,2,2400/field.clientWidth)
  w=field.clientWidth;h=field.clientHeight
  for(let c of [view,paper]){
    c.width=Math.round(w*scale);c.height=Math.round(h*scale)
  }
  ink.setTransform(scale,0,0,scale,0,0)
  markers();refresh=true
}
function project(v,delta=false){
  const m=scene.vp,k=delta?0:1
  return [(m[0]*v[0]+m[4]*v[1]+m[8]*v[2]+k*(1+m[12]))*w/2,
          (-m[1]*v[0]-m[5]*v[1]-m[9]*v[2]+k*(1-m[13]))*h/2]
}
function link(a,b,color,size){
  ink.beginPath();ink.moveTo(...a);ink.lineTo(...b);ink.strokeStyle=color;ink.lineWidth=size;ink.stroke()
}
function point(a,r,color){
  ink.beginPath();ink.arc(a[0],a[1],r,0,2*Math.PI)
  ink.fillStyle=color;ink.fill();ink.strokeStyle='#102536';ink.lineWidth=1.1;ink.stroke()
}
function marker(a,r,color){
  const [x,y,z]=a
  ink.beginPath()
  for(let i=0;i<=40;i++){
    let t=i*Math.PI/20
    const pt=project([x+r*Math.cos(t),.002,z+r*Math.sin(t)])
    if(i===0)ink.moveTo(...pt);else ink.lineTo(...pt)
  }
  ink.strokeStyle=color;ink.lineWidth=2;ink.stroke()
  point(project(a),3.7,color)
}
function transform(index,v,move=true){
  let base=(idx*32+index)*12
  const a=scene.bones
  return [0,4,8].map(n=>a[base+n]*v[0]+a[base+n+1]*v[1]+a[base+n+2]*v[2]+(move?a[base+n+3]:0))
}
function side(n){
  if(n.startsWith('Paw'))return n.slice(3)
  if(/^(Arm|Radius|Scap|Carpus)/.test(n))return 'F'+n.at(-1)
  if(/^(Thigh|Shin|Tarsus)/.test(n))return 'H'+n.at(-1)
  return ''
}
function hue(n){
  let s=side(n)
  return s.endsWith('L')?'#8edbff':s?'#ffbf74':'#fff0c8'
}
function volumes(){
  // Exact orthographic silhouette of each PCA ellipsoid. Eigenvectors
  // of the projected 2x2 covariance yield the two displayed semi-axes.
  let list=[],eye=camera(az,el)
  for(let shape of form.volumes){
    let j=shape.bone,b=shape.basis
    let center=transform(j,shape.c.map((x,i)=>x+form.neutral[j][i][3]))
    let axes=shape.half.map((r,i)=>project(transform(j,b.map(row=>r*row[i]),false),true))
    let X=axes.map(v=>v[0]),Y=axes.map(v=>v[1])
    let xx=dot3(X,X),yy=dot3(Y,Y),xy=dot3(X,Y),delta=Math.hypot(xx-yy,2*xy)
    list.push({pos:project(center),depth:dot3(eye,center),rx:Math.sqrt((xx+yy+delta)/2),
             ry:Math.sqrt(Math.max(0,(xx+yy-delta)/2)),angle:.5*Math.atan2(2*xy,xx-yy),color:hue(form.names[j])})
  }
  for(const a of list.sort((a,b)=>a.depth-b.depth)){
    ink.beginPath();ink.ellipse(...a.pos,a.rx,a.ry,a.angle,0,2*Math.PI)
    ink.fillStyle=a.color+(mode==='solid'?'55':'23');ink.fill()
    ink.strokeStyle=a.color+'ca';ink.lineWidth=1;ink.stroke()
  }
}
function skeleton(){
  let nodes=form.names.map((n,j)=>project(scene.joints.subarray((idx*32+j)*3,(idx*32+j+1)*3)))
  for(let j=2;j<nodes.length;j++){
    const n=form.names[j]
    link(nodes[form.parents[j]],nodes[j],'#0c1a21cc',5)
    link(nodes[form.parents[j]],nodes[j],hue(n),2.3)
    if(n.startsWith('Paw')){
      let p=transform(j,form.paw_rest[n.slice(3)])
      link(nodes[j],project(p),hue(n),2)
    }
  }
  for(let j=1;j<nodes.length;j++)point(nodes[j],j<=6?4.7:3.6,hue(form.names[j]))
}
function overlays(){
  ink.clearRect(0,0,w,h)
  if(mode==='solid'||mode==='combined')volumes()
  if(mode==='bones'||mode==='combined')skeleton()
  if($('contacts').checked){
    let held=d.support[idx].map(x=>x.slice(0,2))
    for(const [bone,x,y,z] of d.contact[idx]){
      let n=form.names[bone]
      if(n.startsWith('Paw')&&held.includes(side(n)))continue
      marker([x,y,z],.05*d.height,'#ffca73')
    }
    for(let k of d.support[idx]){
      let leg=k.slice(0,2),j=form.names.indexOf('Paw'+leg)
      let a=transform(j,form.paw_rest[leg])
      if(k.includes('-rim')){
        let region=d.regions.find(z=>idx>=z.start&&idx<=z.last)
        let vid=d.edges?.[region.name]?.[leg]
        if(vid)a=transform(j,vid)
        else {
          let point=d.contact[idx].find(v=>v[0]===j)
          if(point)a=point.slice(1,4)
        }
      }
      marker(a,.088*d.height,'#63f5d6')
    }
  }
  if($('mass').checked){
    let a=scene.cm.subarray(idx*3,idx*3+3),b=[a[0],.001,a[2]]
    ink.setLineDash([5,4]);link(project(a),project(b),'#c3dfff',1.8);ink.setLineDash([])
    point(project(a),6,'#80b8ff');marker(b,.056*d.height,'#80b8ff')
  }
}
function describe(){
  let title=d.events.filter(x=>x[0]<=idx).at(-1)?.[1]||''
  const angle=(d.bank[idx][0]+d.bank[idx][1])/2
  if(angle>=155 && angle<=205)title='Перекат через спину'
  $('phase').textContent=title
  $('timecode').textContent=num(idx/240,2)+' / '+num((d.frames-1)/240,2)+' с'
  $('scrub').value=idx
  const pc=100*idx/(d.frames-1)
  $('bar').style.background='linear-gradient(to right,#ffcf83 '+pc+'%,#536570 '+pc+'%)'
  if(document.activeElement!==$('frame'))$('frame').value=idx/4
  for(let b of $('markers').children)b.classList.toggle('past',b.dataset.tick<=idx)
  $('bank').textContent=num(d.bank[idx][1],0)+'°'
  $('hip').textContent=num(d.bank[idx][0],0)+'°'
  $('floor').textContent=mm(d.ground[idx])
  let touch=d.contact[idx].map(c=>form.names[c[0]])
  let parts=new Set(touch.map(k=>groups[k]||groups[k.slice(0,-1)]||k))
  let s=Array.from(parts).join(' · ')
  $('supports').textContent=s?s[0].toUpperCase()+s.slice(1):'Нет касания в пределах 5 мм'
  for(let [i,leg] of legs.entries()){
    let cols=$('legs').rows[i].cells,touching=touch.some(n=>side(n)===leg)
    let fixed=d.support[idx].find(k=>k.startsWith(leg))
    cols[1].textContent=fixed?(fixed.endsWith('-rim')?'Край лапы':'Фиксация'):touching?'Касание':'Перенос'
    cols[1].className=fixed?'hold':touching?'touch':''
    let chain=d.chain[leg[0]]
    for(let j=0;j<2;j++){
      let a=d.angles[leg][idx][j],limits=j?chain.heel_limits:chain.bend_limits
      cols[j+2].textContent=num(a,0)+'°'
      cols[j+2].title='Рабочий интервал '+limits.join('–')+'°, сейчас '+num(a,2)+'°'
    }
  }
}
function draw(){
  if(locked||!w||!d)return
  let ratio=Math.max(d.height/.81,form.dimensions[2]/2.25),s=Number($('scale').value)
  let fixedX=(scene.cm[0]+scene.cm[(d.frames-1)*3])*.5
  let fixedZ=(scene.cm[2]+scene.cm[(d.frames-1)*3+2])*.5
  let extent=Math.max(3.92,2.38*w/h)*ratio
  let width=(s||extent)/zoom
  let sceneX=fixedX,sceneZ=fixedZ
  if(shot.follow&&!s){
    let total=0;sceneX=0;sceneZ=0
    for(let k=-48;k<=48;k+=6){
      const offset=3*Math.max(0,Math.min(idx+k,d.frames-1)),weight=54-Math.abs(k)
      sceneX+=weight*scene.cm[offset]
      sceneZ+=weight*scene.cm[offset+2];total+=weight
    }
    sceneX/=total;sceneZ/=total
  }
  let eye=camera(az,el),right=unit3(cross3([0,1,0],eye)),up=cross3(eye,right)
  let center=[sceneX,.55*d.height/.81,sceneZ].map((x,i)=>x+width*(tx*right[i]+ty*up[i]))
  scene.draw(idx,{az,el,cx:center[0],cy:center[1],cz:center[2],width,
                  show:mode==='model'||mode==='combined',lines:$('grid').checked})
  overlays();describe();refresh=false
}
function play(flag){
  if(locked)return
  if(flag&&idx===d.frames-1)idx=0
  playing=flag;baseTime=performance.now();origin=idx
  $('play').textContent=playing?'Пауза':'Пуск'
  refresh=true
}
function seek(t,stop=true){
  if(locked)return
  if(stop)play(false)
  idx=Math.max(0,Math.min(d.frames-1,Math.round(t)))
  baseTime=performance.now();origin=idx;draw()
}
function loop(t){
  if(playing&&!locked){
    const tick=Math.max(0,origin+Math.floor((t-baseTime)*.24*rate))
    let n=Math.min(d.frames-1,tick)
    if(n!==idx){idx=n;refresh=true}
    if(tick>=d.frames-1&&!repeat)play(false)
    if(tick>=d.frames+rate*150&&repeat)seek(0,false)
  }
  if(refresh)draw()
  requestAnimationFrame(loop)
}
function preset(elm){
  az=Number(elm.dataset.az);el=Number(elm.dataset.el)
  for(const b of $('angles').children)b.classList.toggle('on',b===elm)
  tx=ty=0;zoom=1;refresh=true
}
function reset(){
  $('scale').value='0';preset($('angles').firstElementChild)
}
function expand(){
  $('viewer').classList.toggle('large')
  document.body.style.overflow=$('viewer').classList.contains('large')?'hidden':''
  resize()
}
function controls(){
  for(let item of catalog)actions.set(item,btn('forms',item.label,()=>select(item).catch(error)))
  for(let a of $('layers').children)a.onclick=()=>{
    mode=a.dataset.layer;rail('layers',a);refresh=true
  }
  for(let a of $('rates').children)a.onclick=()=>{
    rate=Number(a.dataset.rate);rail('rates',a);play(playing)
  }
  for(let a of $('angles').children)a.onclick=()=>preset(a)
  for(let n of ['contacts','mass','grid','scale'])$(n).onchange=()=>{
    $('key').hidden=!$('contacts').checked
    if(n==='scale'){zoom=1;tx=ty=0}
    refresh=true
  }
  $('play').onclick=()=>play(!playing)
  $('reset').onclick=reset
  $('enlarge').onclick=expand
  $('home').onclick=()=>seek(0)
  $('prev').onclick=()=>seek(idx-4);$('next').onclick=()=>seek(idx+4)
  $('less').onclick=()=>seek(idx-1);$('more').onclick=()=>seek(idx+1)
  $('loop').onclick=()=>{repeat=!repeat;$('loop').setAttribute('aria-pressed',repeat)}
  $('scrub').oninput=e=>seek(Number(e.target.value))
  $('frame').onfocus=()=>play(false)
  $('frame').onchange=e=>{seek(Number(e.target.value)*4);e.target.value=idx/4}
  $('frame').onkeydown=e=>{if(e.key==='Enter')$('frame').blur()}
  window.addEventListener('keydown',e=>{
    if(locked||e.altKey||e.ctrlKey||e.metaKey||e.target.matches('select,input[type=number]'))return
    const k=e.code
    if(k==='Space'){e.preventDefault();play(!playing)}
    if(k==='ArrowRight'||k==='ArrowLeft'){
      e.preventDefault();seek(idx+(k==='ArrowRight'?1:-1)*(e.shiftKey?1:4))
    }
    if(k==='Home'){e.preventDefault();seek(0)}
    if(k==='End'){e.preventDefault();seek(d.frames-1)}
    if(k==='KeyR')reset()
    if(k==='KeyF'||(k==='Escape'&&$('viewer').classList.contains('large')))expand()
  })
  let mouse=null
  field.oncontextmenu=e=>e.preventDefault()
  field.onpointerdown=e=>{
    mouse=[e.clientX,e.clientY,e.button===2||e.shiftKey]
    field.setPointerCapture(e.pointerId)
  }
  field.onlostpointercapture=()=>{mouse=null}
  field.onpointermove=e=>{
    if(!mouse)return
    let dx=e.clientX-mouse[0],dy=e.clientY-mouse[1]
    if(mouse[2]){tx-=dx/w;ty+=dy/w}
    else{
      az+=dx*.43;el=Math.max(2,Math.min(89.95,el+dy*.39))
      for(let b of $('angles').children)b.classList.remove('on')
    }
    mouse[0]=e.clientX;mouse[1]=e.clientY;refresh=true
  }
  field.onwheel=e=>{e.preventDefault();zoom=Math.max(.5,Math.min(4.5,zoom*Math.exp(-e.deltaY*.001)));refresh=true}
  field.ondblclick=reset
  new ResizeObserver(resize).observe(field)
  resize();requestAnimationFrame(loop)
}
controls()
window.ready=select(catalog[0]).catch(error)
