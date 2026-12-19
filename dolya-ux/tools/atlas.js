'use strict'
// A local survey. Text, visibility of the recent trace and selected route are live Godot controls.
function cavernPlate(){
  const ink='#553e28',sepia='#8d6138',pale='#fff3c8'
  const wash=ctx.createRadialGradient(420,265,50,490,300,598)
  wash.addColorStop(0,'#e1cc9f')
  wash.addColorStop(.68,'#cfb37f')
  wash.addColorStop(1,'#99815c')
  ctx.fillStyle=wash;ctx.fillRect(0,0,W,H)
  for(let i=0;i<6400;i++){
    const p=[r()*W,r()*H],s=rand(.3,125)
    cloud(p,s,s*rand(.12,1),pick(['#966a40','#f3e7b9','#79522b','#ffffff']),rand(.006,.052),jitter(.6))
  }
  for(const x of [251,504,749]){
    const fold=jag([[x,0],[x+jitter(4),301],[x+jitter(4),660]],.74,9)
    line(fold,'#714724',4,.061);line(fold,'#714724',1,.21)
    line(fold.map(p=>shift(p,1.3,0)),pale,.8,.42)
  }
  for(let i=0;i<2;i++){
    const seam=jag([[-5,331],[502,328],[1010,331]],.63,10)
    line(seam,i?ink:pale,i?.7:2,i?.16:.33)
  }
  for(let x=45;x<W-20;x+=48)for(let y=42;y<H-21;y+=48){
    stroke([x,y-1.6],[x,y+1.6],ink,.6,.35);stroke([x-1.6,y],[x+1.6,y],ink,.6,.35)
  }
  const banks=[[13,362],[92,334],[158,355],[199,345],[230,370],[291,336],[324,350],[332,369],[381,368],[408,389],[459,398],[512,420],[585,424],[602,460],[640,448],[670,464],[699,468],[708,501],[746,502],[769,544],[832,546],[857,558],[921,529],[1009,552]]
  function coast(pts){
    const border=jag(pts,4.2,12,3)
    const water=ctx.createLinearGradient(0,327,-62,656)
    water.addColorStop(0,'#809b83');water.addColorStop(.76,'#4e7673');water.addColorStop(1,'#52695d')
    const edge=border.concat([[1010,H+5],[-10,H+4]])
    shape(edge,water,null,0,.91)
    ctx.save();ctx.clip()
    for(let i=0;i<2900;i++){
      const p=[rand(-5,W),rand(334,H)],a=rand(1,24)
      line([p,shift(p,a,-.3),shift(p,a+4,.1)],pick([pale,'#1b443d','#9ba677']),rand(.3,1.5),rand(.12,.48))
    }
    for(let i=1;i<30;i++){
      line(border.map(([x,y])=>[x+jitter(.4),y+i*4+Math.sin(x*.087+i*.2)*2]),i%3?pale:ink,rand(.38,1.25),Math.min(.73,2.4/i))
    }
    ctx.restore()
    line(border,pale,4,.72);line(border,ink,1.35,.93)
    for(let i=0;i<border.length;i+=7) {
      let p=border[i];stroke(p,shift(p,jitter(4),rand(-11,-1)),sepia,.86,.54)
    }
  }
  function ridge(pts,sign=1,amp=28) {
    const edge=jag(pts,4.7,14,2)
    const outside=edge.map(([x,y])=>[x-8+jitter(2),y+sign*amp*(.74+.28*Math.sin(x*.082))+jitter(4)])
    shape(edge.concat([...outside].reverse()),'#856441',null,0,.22)
    line(edge,pale,3.8,.62);line(edge,ink,1.2,.93)
    for(let i=1;i<edge.length;i++){
      const p=edge[i],q=outside[i]
      for(let j=0;j<3;j++){
        const a=mix(edge[i-1],p,j/3),b=mix(outside[i-1],q,j/3)
        stroke(a,bumped(mix(a,b,rand(.2,.94))),ink,rand(.23,1.02),rand(.27,.76))
      }
      if(r()<.1) rough([p,shift(q,-4,sign*4),shift(q,jitter(15),sign*16)],sepia,.51,.5)
    }
    for(let i=1;i<5;i++){
      line(outside.map(([x,y])=>[x-i*3+jitter(1),y+sign*i*6+jitter(1.7)]),ink,.51,.6-i*.11)
    }
  }
  ridge([[-15,127],[27,130],[66,196],[105,153],[145,162],[197,148],[213,86],[304,102],[367,121],[437,77],[472,61],[531,71],[616,45],[658,93],[683,85],[702,117],[770,131],[796,186],[834,212],[813,267],[902,305],[954,353],[1014,332]],-1,39)
  ridge([[-32,287],[131,277],[178,307],[205,300],[227,278],[252,297],[275,284],[310,310],[342,310],[434,336],[467,371],[542,378],[602,401],[648,423],[667,403],[710,423]],-1,21)
  ridge([[283,298],[314,238],[332,249],[359,240],[465,251],[488,229],[528,250],[547,312],[582,344],[638,355],[666,396]],1,24)
  ridge([[977,437],[944,413],[910,455],[852,459],[858,481],[852,515],[898,511],[970,470],[1020,450]],1,14)
  coast(banks)
  function tinyMountain(p,w,h){
    const a=shift(p,-w,0),b=shift(p,-w*.16,-h),c=shift(p,w,0)
    shape([a,b,c],'#c7a770',ink,.87,.85,false)
    const lip=shift(p,0,-1)
    shape([lip,b,c],ink,null,0,.17)
    for(let j=0;j<15;j++){
      const v=j/16
      rough([mix(b,lip,v),mix(b,c,Math.min(1,v+.16))],ink,.66,.9,.42)
    }
    for(let j=0;j<4;j++)rough([mix(a,b,r()),shift(p,-r()*w*.42,jitter(2))],ink,.48,.54)
  }
  for(const [x,y,size] of [[74,76,.6],[104,99,.9],[48,121,.58],[102,121,1.27],[686,141,.62],[727,153,.87],[765,207,1.41],[700,188,.66],[627,177,.82],[71,293,.71],[77,298,.92],[415,296,.47],[454,291,.56],[497,306,.76],[530,318,.49],[950,329,.98]]){
    tinyMountain([x,y],size*33,size*52)
  }
  for(const pt of [[781,481],[258,352],[315,282],[578,383],[387,282],[162,282],[890,404],[831,277],[610,244],[661,219]]){
    for(let i=0;i<11;i++){
      let p=shift(pt,jitter(24),jitter(14)),w=rand(.36,3.3)
      oval(p,w,w*.75,ink,.55);oval(shift(p,-.4,-.92),w*.73,w*.5,pale,.61)
    }
  }
  const dock=(p,rot)=>{
    ctx.save();ctx.translate(...p);ctx.rotate(rot)
    for(let j=0;j<6;j++){
      const off=j*4
      shape([[0,off],[18,off],[18,off+4],[0,off+4]],'#b08452',ink,1)
    }
    for(const a of [[0,0],[18,0],[18,24],[0,24]])oval(a,2.35,2.35,ink)
    ctx.restore()
  }
  dock([298,327],.65);dock([722,476],.69)
  // Two shore slashes and watch huts. No physical shortcut through unseen ground.
  for(const p of [[812,421],[819,420]])rough([p,shift(p,8,-14)],ink,2.4)
  for(const [x,y] of [[117,217],[134,227],[134,208],[112,241]]) {
    shape([[x-8,y],[x-8,y-13],[x,y-22],[x+8,y-13],[x+8,y],[x,y+2]],'#d5bc8d',ink,1.3)
    shape([[x-10,y-12],[x-2,y-25],[x+11,y-13],[x+6,y-9]],'#954c30',ink,.8)
    stroke([x,y-1],[x,y-7],ink,2.5)
  }
  // Compass drawn with a dry pen.
  const O=[895,103]
  const axis=(a,s)=>shift(O,Math.sin(a)*s,-Math.cos(a)*s)
  for(const j of [17,38,44,47])shape(seq(80,i=>axis(i/80*tau,j+jitter(.34))),null,ink,j===44?1.5:.65)
  for(let k=0;k<64;k++)stroke(axis(k*tau/64,39),axis(k*tau/64,k%4?42.5:46),ink,.76)
  for(let k=0;k<8;k++){
    let a=k*tau/8,b=axis(a,k%2?34:k===0?68:57)
    shape([b,axis(a-.62,12),O],k===0?'#914c31':ink,ink,.85)
    shape([b,axis(a+.62,12),O],pale,ink,.85)
  }
  oval(O,5,5,ink);oval(O,2,2,pale)
  // Abraded border.
  for(let i=0;i<6;i++)rough([[7+i,9+i],[991-i,8+i],[992-i,651-i],[6+i,653-i],[7+i,9+i]],ink,1,.21,.65)
  for(let i=0;i<1600;i++){
    const v=Math.floor(r()*4),a=[r()*W,r()*H];a[v%2]=(v<2?0:(v%2?H:W))+jitter(9)
    cloud(a,r()*12,r()*7,ink,r()*.12)
  }
}
