'use strict'
// A riverside trading settlement. The warp, hatching and chipped paint are generated from one seed.
function villagePlate(){
  const ink='#27211f',wood='#533827',brown='#876249',snow='#ebd4a3'
  const drawQueue=[]
  const later=(y,fn)=>drawQueue.push({y,fn})
  const outline=(pp,base,weight=.84,op=1,edge=ink)=>shape(jag(pp.concat([pp[0]]),.43,6),base,edge,weight,op)
  const quad=(pp,u,v)=>mix(mix(pp[0],pp[1],u),mix(pp[3],pp[2],u),v)
  const patch=(pp,u,v,w,h)=>[quad(pp,u,v),quad(pp,u+w,v),quad(pp,u+w,v+h),quad(pp,u,v+h)]
  const terrain=ctx.createLinearGradient(360,120,1120,920)
  terrain.addColorStop(0,'#647158');terrain.addColorStop(.59,'#878357');terrain.addColorStop(1,'#716440')
  ctx.fillStyle=terrain;ctx.fillRect(0,0,W,H)
  for(let i=0;i<20000;i++){
    const a=rand(.2,58)
    cloud([rand(-47,W+40),rand(-32,H+31)],a,a*rand(.12,.75),pick(['#40351d','#afb07a','#6a624d','#d89649','#473c29','#597155','#ab954c']),rand(.035,.3),jitter(.6))
  }
  const linesGround=[]
  function slope(p,top,far){
    const c=far?'#6c6850':'#534942'
    shape([p,shift(p,-4,-1*top),shift(p,23,-top*.97),shift(p,27,.6)],c,ink,.68,.94)
  }
  function crag(x,y,w,h,near){
    const base=pick(near?['#554c3e','#68614f','#60564b','#65584d']:['#757064','#79705d','#665f4d','#655a45'])
    const top=[x+jitter(w*.22),y-h]
    const shoulder=shift(top,w*rand(.12,.51),rand(0,h*.07))
    const left=[x-w*.68,y-h*.52]
    const right=[x+w*.59,y-h*.24]
    oval([x+w*.09,y-2],w*.81,w*.23,'#151921',.32)
    outline([[x-w*.73,y],left,top,shoulder,right,[x+w*.56,y]],base,.6,.96)
    outline([top,shoulder,right,[x+w*.62,y],[x+w*.05,y-h*.08]],lit(base,.64),.8,.93)
    outline([left,top,[x-w*.19,y-h*.24],[x-w*.63,y]],lit(base,1.4),.6,.81,base)
    for(let i=0;i<27;i++){
      const p=shift(mix(top,[x-w*.12,y],r()),jitter(.15*w),0),q=shift(p,-rand(-1,w*.15),h*rand(.07,.37))
      if (q[1]<y)rough([p,q],pick([ink,ink,snow]),rand(.4,1.2),rand(.18,.62),.56)
    }
  }
  const centre=y=>395+122*Math.cos(y*.0104+.13)-y*.125
  const spread=y=>68+y*.066+9*Math.sin(y*.025)
  const bank=(y,l=1)=>centre(y)+spread(y)*l+5*Math.sin(y*.035)+2*Math.sin(y*.12)+2*Math.sin(y*.23)
  const banks=[-1,1].map(s=>seq(410,i=>[bank(i*2.5-40,s)+jitter(2),i*2.5-40]))
  const river=banks[0].concat([...banks[1]].reverse())
  line(river,'#453a27',48,.34);line(river,'#b49d6e',29,.77);line(river,'#75664b',14,.96)
  const water=ctx.createLinearGradient(300,0,320,900)
  water.addColorStop(0,'#516966');water.addColorStop(.4,'#466766');water.addColorStop(.77,'#335956');water.addColorStop(1,'#233d3d')
  shape(river,water,'#292820',2.2)
  ctx.save();ctx.clip()
  for(let i=0;i<4800;i++){
    const x=rand(30,670),y=rand(0,H)
    cloud([x,y],rand(1,63),rand(.2,8),pick(['#182e36','#9ac1b2','#1b3037','#ab9f77']),rand(.025,.16),jitter(.27))
  }
  for(const path of banks) {
    const right=path===banks[1]
    line(path,'#13291f',19,.36)
    line(path,'#14231e',5,.41)
    for(let j=1;j<=7;j++){
      const lip=path.map(([x,y])=>[x+(right?-1:1)*(j*3.4+Math.sin(y*.11)*j*.85)+jitter(1),y])
      line(lip,j===1?'#e7d6a0':'#83a891',1, .73/j)
    }
  }
  for(let i=0;i<11000;i++){
    const y=rand(0,H),x=centre(y)+jitter(spread(y)),ref=clamp(1-Math.abs(x-313+10*Math.sin(y*.05))/58)
    const col=r()<.17+ref*.49 ? '#f5cb86' : pick(['#162326','#4a7773','#9abcd0'])
    const len=rand(1,17)+ref*11
    stroke([x,y],[x+len,y+rand(-.8,1.2)],col,rand(.25,1.15),rand(.09,.55))
  }
  ctx.restore()
  // The trade road forks towards the river and narrows above the houses.
  function road(pts,w){
    const path=jag(pts,w*.1,9,2)
    linesGround.push({path,w})
    line(path,'#493522',w+10,.25);line(path,'#ae9063',w+4,.85);line(path,'#b89a6b',w,.87)
    for(let i=1;i<path.length;i++){
      let a=path[i-1],b=path[i]
      for(let j=0;j<w*.24;j++){
        const s=rand(.51,4.4)
        cloud([a[0]+jitter(w*.5),a[1]+jitter(w*.41)],s,s*.55,pick(['#e4c792','#886241','#624a30','#b1a074']),rand(.06,.36))
      }
    }
    for(const flank of [-.21,.21]){
      const normal=pts.map((p,i)=>{
        const a=pts[Math.max(0,i-1)],b=pts[Math.min(pts.length-1,i+1)],z=w*flank/(dist(a,b)||1)
        return shift(p,(a[1]-b[1])*z,(b[0]-a[0])*z)
      })
      rough(normal,'#5b402a',1.53,.4,1.35)
      rough(normal.map(p=>shift(p,1,1.7)),snow,.85,.58,.78)
    }
  }
  road([[1567,955],[1450,815],[1276,715],[1141,614],[995,570],[860,535],[761,485],[676,405],[554,365],[415,357],[341,387]],43)
  road([[576,637],[692,594],[850,543],[975,425],[1038,367],[1123,335],[1180,272],[1255,226],[1330,190]],35)
  road([[645,969],[700,810],[716,692],[682,592],[682,492],[731,375],[864,319],[1001,304],[1092,251],[1100,192],[1040,100],[1028,-55]],20)
  road([[-50,422],[90,441],[168,497],[245,538],[318,580],[357,623]],24)
  road([[813,531],[817,637],[868,672],[955,698],[1079,714],[1265,698]],14)
  road([[52,787],[135,670],[182,583],[260,515],[274,451],[170,376]],11)
  for(let i=0;i<18;i++) {
    const x=910+jitter(132),y=514+jitter(47)
    cloud([x,y],rand(35,108),rand(25,84),'#bd9b6b',.26)
  }
  // Crofts and narrow strips of a recently broken field.
  function field(x,y,w,h,angle,seed){
    ctx.save();ctx.translate(x,y);ctx.rotate(angle)
    const pp=[[0,0],[w,0],[w+18,h],[6,h]]
    outline(pp,pick(['#878451','#968853','#9e8a4c','#96764e']),.68,.74,'#5a4930')
    for(let i=0;i<h;i+=3.8) {
      const t=i/h
      const a=quad(pp,0,t),b=quad(pp,1,t)
      rough([a,b],(i%8<3)?'#454529':'#514225',1.56,.43,.57)
      for(let j=0;j<w/2;j++){
        const p=bumped(mix(a,b,r()),1)
        stroke(p,shift(p,-.6,rand(-3.2,-.4)),pick(seed?['#dcb849','#ffff9a','#ffde83']:['#bec179','#63663c','#2f5027']),rand(.31,1.4),.69)
      }
    }
    ctx.restore()
  }
  for(const [x,y,w,h,a] of [[-90,533,168,75,.39],[-45,652,143,69,.19],[866,789,190,103,-.2],[1041,794,186,99,.27],[1281,531,218,87,.43],[1312,410,158,121,.36],[1487,507,189,104,.41],[1120,457,135,90,-.23]])field(x,y,w,h,a,r()<.5)
  function tree(x,y,s,ever=false,gold=false){
    const q=s*rand(.4,.69)
    const p=[x,y]
    oval(shift(p,q*.54,0),q*1.25,q*.38,ink,.51,.04)
    stroke(p,[x+jitter(1.7),y-s*.72],'#392c21',s*.082)
    if(ever) {
      const hue=pick(['#31483c','#324a34','#3f5143','#35443a','#23382f'])
      for(let j=0;j<7;j++){
        let at=y-s*(.21+j*.108),s2=s*(.25-j*.027)
        let v=[[x,at-s*.17]]
        for(let l=-6;l<=6;l++)v.push([x+s2*(l/6+jitter(.21)),at-s*.037*Math.abs(l/6)+jitter(s*.038)])
        shape(v,lit(hue,.67+j*.085),ink,.45,.95)
        for(let l=0;l<9;l++){
          const a=[x+rand(-.12,.01)*s2,at-s*.1+jitter(.036*s)]
          const c=[x-rand(.14,.81)*s2,at+jitter(.018*s)]
          stroke(a,c,lit(hue,rand(1.1,2.1)),rand(.44,1),.7)
        }
      }
    } else {
      const hue=pick(gold?['#a77b32','#a05224','#b08544']:['#526138','#657140','#5c653e','#465536','#7f8742'])
      for(let i=0;i<24;i++) {
        const a=r()*tau,z=Math.sqrt(r()),b=[x+z*Math.cos(a)*q*.63,y-s*.56+z*Math.sin(a)*s*.272]
        const litSide=clamp((x-b[0]+y-s*.47-b[1])/(s*.49))
        const size=rand(.16,.42)*q
        cloud(b,size,size*rand(.65,1.04),lit(hue,rand(.48,.81)+litSide*.65),.98)
        for(let j=0;j<4;j++)cloud(shift(b,jitter(size*.56)-size*.18,jitter(size*.44)-size*.34),rand(.32,1.56),rand(.49,1.37),lit(hue,rand(1.3,1.9)),.34+litSide*.59)
      }
    }
  }
  function stones(p,width){
    for(let i=0;i<width;i++){
      const a=shift(p,jitter(width),jitter(width*.38)),z=rand(.6,3)
      cloud(a,z*1.4,z*.7,ink,.63)
      cloud(shift(a,-.42,-.75),z,z*.64,pick(['#ad9467','#927e6d','#bbab86']),.83)
    }
  }
  for(let k=0;k<200;k++) {
    const y=r()*H
    stones([bank(y,pick([-1,1])),y],rand(1,10))
  }
  for(let k=0;k<90;k++){
    const x=1060+r()*580,y=-15+(x-990)*.43+r()*50
    const a=rand(55,130),b=rand(105,266)
    later(y-15,()=>crag(x,y,a,b,false))
  }
  function cliffMouth(x,y){
    for(let i=0;i<7;i++) crag(x+jitter(60),y+rand(-8,8),rand(38,91),rand(67,154),true)
    const black=[[x-43,y+3],[x-33,y-37],[x-29,y-51],[x+3,y-57],[x+28,y-34],[x+41,y-1]]
    outline(black,'#1d211e',2.1)
    for(let i=0;i<2;i++){
      const a=[x-36+5*i,y-6*i],b=shift(a,3,-41),c=shift(b,62-10*i,0),d=shift(c,3,41)
      line([a,b,c,d],ink,7)
      line([a,b,c,d],i?'#553928':'#a47143',3.65)
      line([shift(a,-1,0),shift(b,-1,-1),shift(c,-1,-1)],'#e4ae72',1)
      stroke(b,shift(b,12,16),wood,3);stroke(c,shift(c,-11,16),wood,3)
    }
    for(let j=0;j<2;j++) {
      const pt=[x-24+j*50,y-19]
      glow(pt,14,'#de7020',.85)
      oval(pt,1.6,3,'#fdde76')
    }
    for(let j=0;j<2;j++)stones([x-50+j*98,y+4],20)
  }
  later(232,()=>cliffMouth(1230,227))
  function house([x,y,w,d,h,angle,kind='hut',type='tile']){
    const roofColor=type==='slate'?pick(['#4d5158','#48535a','#6a6661','#565a55']):type==='straw'?pick(['#9a743f','#987341','#b19054']):pick(['#924930','#7b3b2b','#a45636','#935034','#803b29','#79452f'])
    const wall=pick(['#ccb88c','#ac9670','#c7aa72','#d0b98b','#c4a682'])
    const sh=kind==='tower'?d*.59:kind==='shop'?d*.41:d*.685
    const a=angle*Math.PI/180
    const t=(u,v,l=0)=>[x+Math.cos(a)*u-Math.sin(a)*v,y+.54*(Math.sin(a)*u+Math.cos(a)*v)-l]
    const pt=(i,j,z=0)=>t(w*i*.5,d*j*.5,h*z)
    const dark='#342823'
    const stops=[pt(-1,-1),pt(1,-1),pt(1,1),pt(-1,1)]
    const over=stops.map(p=>shift(p,h*.8+14,h*.43+7))
    shape([...stops.slice(0,2),...over.slice(1),stops[3]],ink,null,0,.33)
    oval([x,y+3],w*.68,d*.43,ink,.38)
    const wallSurface=(points,qty,facing)=>{
      outline(points,facing?wall:lit(wall,.72),1.2)
      const span=dist(points[0],points[1])
      const floors=h>51?2:1
      const stone=(kind==='smith'||kind==='tower')
      for(let j=0;j<h;j+=3.8) {
        const t=j/h
        rough([quad(points,0,t),quad(points,1,t)],pick(stone?[ink,ink,wood]:[brown,wood,snow]),.76,.39,.56)
        if(stone)for(let k=0;k<span/6;k++){
          let u=r();stroke(quad(points,u,t),quad(points,u,t+.057),ink,.51,.5)
        }
      }
      for(let j=0;j<floors;j++){
        const step=1/floors,bottom=(1+j)*step
        for(let i=0;i<qty;i++){
          const a=i/qty,b=1/qty
          const top=step*j
          if(!stone){
            const tr=[quad(points,a+b*.07,bottom-.03),quad(points,a+b*.93,top+.02)]
            if(i%3===0) stroke(...tr,wood,1.9,.84)
          }
          if(i===Math.floor(qty/2) && j===floors-1 && facing && kind!=='tower'){
            const q=patch(points,a+b*.19,top+step*.29,b*.62,step*.71)
            outline(q,wood,1.52)
            for(let k=0;k<8;k++)stroke(quad(q,k/8,.01),quad(q,k/8,.97),k%2?ink:brown,.64)
            stroke(quad(q,.1,.79),quad(q,.85,.66),ink,1)
            const c=quad(q,.84,.61)
            oval(c,1.25,1.46,'#ebac50')
            const eave=patch(points,a+b*.067,top+step*.27,b*.87,step*.035)
            outline(eave,lit(wall,.69),.71)
            const porch=[q[3],q[2],shift(q[2],-3,4),shift(q[3],-3,4)]
            outline(porch,lit(wall,.73),.87)
          }else{
            const q=patch(points,a+b*.29,top+step*.29,b*.44,step*.35)
            outline(q,dark,.78)
            const bright=r()>.53
            if(bright){
              shape(patch(q,.14,.12,.72,.74),pick(['#ffcc6f','#ecc38a','#efa653']),null,.5,.95)
              glow(quad(q,.5,.5),13,'#ed971e',.38)
            }
            stroke(quad(q,.5,0),quad(q,.5,1),wood,.78)
            stroke(quad(q,0,.38),quad(q,1,.38),wood,.74)
            stroke(quad(q,-.13,1.07),quad(q,1.13,1.07),ink,1.2)
          }
        }
        stroke(quad(points,0,top),quad(points,1,top),dark,2)
        stroke(quad(points,0,bottom),quad(points,1,bottom),dark,2)
      }
      if(!stone)for(let i=0;i<=qty;i++)stroke(quad(points,i/qty,0),quad(points,i/qty,1),wood,2.2)
      line(points,ink,1.1)
    }
    const sign=angle<0?-1:1
    const front=[pt(-1,1,1),pt(1,1,1),pt(1,1,0),pt(-1,1,0)]
    wallSurface(front,Math.max(2,Math.round(w/20)),true)
    const end=[pt(sign,1,1),pt(sign,-1,1),pt(sign,-1),pt(sign,1)]
    wallSurface(end,Math.max(2,Math.round(d/18)),false)
    const tip=t(sign*w*.50,0,h+sh)
    outline([end[0],end[1],tip],lit(wall,.78))
    for (let j=0;j<4;j++)stroke(mix(end[0],end[1],(j+1)/5),tip,wood,1.4)
    oval(shift(tip,0,sh*.65),2.6,3,dark)
    function surface(p,base){
      outline(p,base,1.1)
      const count=Math.max(4,Math.ceil(dist(p[0],p[3])/4.8)),n=Math.round(w/5)
      const straw=type==='straw'
      if(straw){
        for(let k=0;k<w*2;k++){
          const t=r()
          rough([quad(p,t,r()*.31),quad(p,t,.92+r()*.12)],pick([ink,snow,wood]),rand(.3,1),rand(.12,.45),.48)
        }
      } else {
        for(let row=0;row<count;row++){
          const c=row/count,dy=1/count
          for(let col=0;col<n;col++){
            const start=(col+.35*(row%2))/n
            shape(patch(p,start,c,1/n,dy),lit(base,rand(.71,1.27)),null,.4,.92)
            stroke(quad(p,start,c+.035),quad(p,start,c+dy),ink,.55,.43)
            stroke(quad(p,start,c+dy),quad(p,start+.7/n,c+dy),snow,.71,r()*.62)
          }
          rough([quad(p,0,c),quad(p,1,c)],dark,.68,.67,.41)
        }
      }
      line([...p,p[0]],ink,1.48)
      stroke(p[3],p[2],dark,2)
      stroke(shift(p[0],0,-.7),shift(p[1],0,-1),snow,1.24,.65)
    }
    const L=t(-w*.54,0,h+sh),R=t(w*.54,0,h+sh)
    surface([L,R,pt(1.09,-1.14,1),pt(-1.09,-1.14,1)],lit(roofColor,1.24))
    surface([L,R,pt(1.09,1.14,1),pt(-1.09,1.14,1)],lit(roofColor,angle>0?.83:1.04))
    stroke(L,R,'#49362c',3)
    stroke(shift(L,-1,-1),shift(R,-1,-1),'#d3955e',1.8)
    if(w>51 && kind!=='tower'){
      const l=t(w*.23,d*.08,h+sh*.79)
      chimney(l[0],l[1],kind==='smith'?12:7,sh*.33+12,kind==='smith'||kind==='inn'||r()>.63)
    }
    if(kind==='inn'||kind==='hall'){
      const land=pt(-.56,1,1)
      stroke(land,shift(land,-5,9),dark,3)
      stroke(shift(land,-5,9),shift(land,-20,4),dark,2)
      const sign=shift(land,-14,8)
      oval(shift(sign,1,4),6.6,8,'#b9994a');oval(shift(sign,1,4),5.4,6.6,'#274436')
      stroke(shift(sign,-2,0),shift(sign,3,7),snow,1)
      stroke(shift(sign,2,0),shift(sign,-2,8),snow,1)
    }
    if(kind==='tower'||kind==='hall')flag(...shift(L,1,0),kind==='tower'?24:16)
  }
  function chimney(x,y,w,h,smoke){
    outline([[x,y],[x,y-h],[x+w,y-h],[x+w,y+2]],'#a08269',1)
    outline([[x+w,y+2],[x+w,y-h],[x+w+5,y-h-2],[x+w+5,y-2]],'#56443e',.91)
    for(let b=5;b<h;b+=3)stroke([x,y-b],[x+w,y-b+2],wood,.75)
    stroke([x-1.6,y-h+.2],[x+w+4,y-h-.8],'#49362e',3.7)
    if(smoke)for(let j=0;j<75;j++){
      const u=j/75
      cloud([x+3-u*u*66+4*Math.sin(u*11)+jitter(4),y-h-u*75],3+u*18,3+u*12,'#eaddc0',(.34-u*.32)*.37)
    }
  }
  function flag(x,y,s){
    stroke([x,y],[x,y-s],ink,1.45)
    shape([[x,y-s],[x-24,y-6-s],[x-16,y+5-s],[x-24,y-s+8],[x,y-s+12]],'#b24c2e',wood,.85)
    stroke([x-7,y-s+2],[x-10,y-s+8],snow,1.26)
    stroke([x-10,y-s+1],[x-13,y-s+7],snow,1.21)
  }
  function stall(x,y,w,tone){
    const p=[[x-w*.5,y-22],[x+w*.48,y-15],[x+w*.33,y-6],[x-w*.67,y-13]]
    for(const i of [0,1,2,3])stroke(p[i],shift(p[i],0,18),wood,1.4)
    outline(p,tone)
    for(let k=0;k<10;k++){
      const q=patch(p,k/10,0,.1,1)
      const ct=k%2?snow:tone
      shape(q,ct)
      oval(shift(mix(q[2],q[3],.5),-.2,1.2),w*.05,2.7,lit(ct,.86))
    }
    for(let i=0;i<14;i++){
      const pt=shift(quad(p,r(),.86),0,13)
      oval(pt,2.7,2.2,pick(['#e4aa59',brown,'#ac5934',wood]))
    }
  }
  function fence(a,b,n,wall=false){
    const col=wall?'#6a4d39':'#65523b'
    const ht=wall?15:6
    for(let i=0;i<=(wall?n*3:n);i++){
      const u=i/(wall?n*3:n),p=mix(a,b,u),q=shift(p,-.6,-ht+jitter(2))
      stroke(p,q,col,wall?3.5:2)
      stroke(shift(p,-1,0),shift(q,-.92,-1),snow,wall?.86:.5,.69)
      if(wall)oval(q,1.7,.76,'#b79e71')
    }
    for(const dy of wall?[5,10]:[2,5])line([shift(a,0,-dy),shift(b,0,-dy)],ink,1.1,.94)
  }
  function cart(x,y){
    for(let a=-1;a<=1;a+=2){
      oval([x+a*9,y+3],5,5,ink)
      oval([x+a*9,y+3],3,3,'#b4995f')
      stroke([x+a*5,y],[x+a*5+5,y+15],wood,1.6)
    }
    outline([[x-12,y-10],[x+10,y-6],[x+14,y+3],[x-7,y]],brown)
    for(let i=0;i<5;i++)stroke([x-10+i*4.4,y-8],[x-7+i*4.4,y],lit(wood,1.2),1.5)
  }
  function dock(x,y,w,angle) {
    ctx.save();ctx.translate(x,y);ctx.rotate(angle)
    shape([[1,-7],[w,-10],[w,17],[-1,11]],ink,null,0,.5)
    for(let i=0;i<w;i+=4.5){
      const a=rand(7,12),b=rand(8,12)
      outline([[i,-a],[i+5,-a],[i+5,b],[i,b]],pick(['#997952','#9d865a','#ae8d65','#796346']),.79)
    }
    for(let i=0;i<=w;i+=18)for(let f of [-9,9]){
      stroke([i,f+3],[i,f-7],wood,4.2);oval([i,f-7],2.08,1.42,snow)
    }
    ctx.restore()
  }
  function boat(x,y,scale,theta,cargo){
    ctx.save();ctx.translate(x,y);ctx.rotate(theta);ctx.scale(scale,scale)
    oval([5,4],42,12,'#12272a',.6)
    const shape1=[[-49,0],[-35,-7],[-14,-10],[29,-9],[40,-4],[45,3],[32,9],[7,10],[-33,8]]
    outline(shape1,'#755134',1.8)
    outline(shape1.map(p=>[p[0]*.91,p[1]*.83]),'#403d29',.95)
    line(shape1.slice(0,5),snow,1.25)
    for(let i=-31;i<35;i+=7)stroke([i,-7],[i,7],brown,3.8)
    if(cargo){
      for(let j=0;j<20;j++){
        const a=[jitter(24),jitter(6)]
        oval(a,4.6,3.1,pick(['#836445','#c5a06e','#664b36']))
      }
    }
    ctx.restore()
  }
  const specs=[
    [239,527,105,58,39,23,'inn'],[169,473,53,35,27,-26,'hut','straw'],[112,521,41,26,26,12],[80,552,65,41,27,-18,'hut','straw'],
    [211,608,45,33,23,27],[295,595,60,28,21,-45,'hut','slate'],[180,352,62,35,41,-22],[96,325,72,37,26,14,'hut','straw'],
    [437,310,64,28,33,27],[454,401,59,32,28,17,'hut','slate'],[516,427,56,35,38,12],
    [474,232,51,32,24,-25,'hut','straw'],[512,304,58,35,25,19,'hut','straw'],
    [550,269,79,31,34,27,'hut','straw'],[554,225,57,38,33,7,'hut','slate'],
    [604,388,75,27,34,23,'hut','slate'],[655,345,121,63,59,-17,'inn'],[661,305,49,44,72,-19,'tower','slate'],
    [678,231,51,35,31,-21,'hut','straw'],[742,287,59,39,34,32,'hut','slate'],
    [818,289,68,31,32,32],[877,257,66,34,45,-25,'hut','slate'],
    [566,468,49,36,19,23,'hut','straw'],[618,482,47,37,29,25],[601,545,68,37,31,-30,'hut','slate'],
    [769,422,56,29,29,32],[830,384,74,40,39,-22,'smith','slate'],[890,350,48,30,31,17],
    [919,467,127,52,43,21,'hall'],[964,381,67,38,39,16,'hut','slate'],[999,442,41,27,24,-28],
    [1056,448,67,44,37,10,'hut','straw'],[1054,524,52,35,23,-29],
    [1112,420,54,31,25,-25],[1061,405,44,29,31,-32,'hut','straw'],
    [1166,343,39,24,17,-28,'hut','slate'],[1214,366,43,28,27,24,'hut','straw'],[1255,402,53,29,36,-21],
    [1004,279,79,47,55,-16,'hall','slate'],[932,211,42,38,72,-9,'tower','tile'],[1008,205,51,33,24,14,'hut','straw'],
    [1049,355,43,31,19,-18,'hut','slate'],[1109,305,54,31,25,-33,'hut','straw'],
    [1159,244,50,37,47,12,'tower','slate'],[1252,291,42,33,43,12,'tower','slate'],
    [815,702,65,36,31,-23],[855,624,52,27,24,17,'hut','straw'],[750,635,35,25,29,-20],
    [933,642,81,39,41,23,'smith','slate'],[1033,640,77,41,29,21,'hut','straw'],
    [846,782,74,34,38,16,'hut','straw'],[972,740,52,26,25,17],[1146,691,68,41,37,-12],
    [1244,623,55,34,32,32,'hut','straw'],[1350,675,61,34,34,-27,'hut','slate'],
    [1488,726,75,42,41,-10],[1358,808,62,45,45,21,'hut','straw'],[1456,836,91,36,29,27,'hut','straw'],
    [659,742,68,32,27,27,'hut','slate'],[559,802,94,47,26,11],[435,807,43,27,19,-23,'hut','straw']
  ]
  function onRoad(x,y,margin){
    for (let {path,w} of linesGround) {
      for(let j=0;j<path.length;j+=2){
        if(Math.abs(x-path[j][0])>margin+w*.5)continue
        if(Math.abs(y-path[j][1])<=margin+w*.5)return true
      }
    }
    return false
  }
  for(let i=0;i<6500;i++){
    const x=r()*1780-75,y=r()*1080-70
    if(Math.abs(x-centre(y))<spread(y)+6||onRoad(x,y,6))continue
    if(Math.hypot((x-1240)*.74,y-205)<105 || Math.hypot(x-935,(y-498)*1.25)<150)continue
    if(specs.some(([a,b,w,d])=>Math.abs(a-x)<w/2+14 && Math.abs(y-b)<d*.43+19))continue
    const forest=(x<160&&y<278)||(y<125)||(x>1240&&y<405)||(y>775&&x<650)|| (x>1430&&y>500) || (x<110&&y>610)
    if(!forest && r()>.15) continue
    const s=forest?rand(32,90):pick([rand(3,14),rand(7,25),rand(18,43)])
    later(y,()=>tree(x,y,s,r()<.52,r()<.147))
  }
  for(const s of specs)later(s[1],()=>house(s))
  for(let i=0;i<5;i++){
    const x=1271+i*33,y=278+i*17
    later(y,()=>fence([x,y],[x+33,y+17],5,true))
  }
  for(let k=0;k<6;k++){
    const x=839+42*k,y=497+k*10
    later(y,()=>stall(x,y,31,k%2?'#8a3732':'#31635d'))
  }
  for(let k=0;k<3;k++){
    const x=932+k*35,y=573+k*6
    later(y,()=>stall(x,y,26,k%2?'#ce913b':'#59733d'))
  }
  for(const [x,y,a] of [[288,558,12],[691,340,20],[646,493,23],[1163,433,24],[599,673,-18],[830,586,17],[895,659,-15],[1180,614,23],[1344,610,18]]){
    later(y,()=>fence([x-21,y-a/2],[x+23,y+a/2],7))
    later(y-2,()=>cart(x-7,y-3))
  }
  // Moorings and a ferry. Only existing destinations receive labels in the UI.
  for(const [x,y,w,angle] of [[bank(387)+9,387,61,2.77],[bank(623,-1)-7,623,76,-.22],[bank(631)+7,631,80,2.89],[bank(748)+6,748,71,2.92],[bank(501)+8,501,64,2.47],[bank(691)+6,691,49,3.11]])later(y,()=>dock(x,y,w,angle))
  for(const [x,y,s,a] of [[425,640,.78,-.2],[463,665,.7,-.31],[421,706,.54,.32],[479,593,.56,.67],[400,546,.81,.61],[220,249,.42,1.23],[346,435,.45,.87],[262,404,.35,-.32],[346,785,.57,-.44]])later(y,()=>boat(x,y,s,a,s>.6))
  for(let k=0;k<150;k++) {
    const road=pick(linesGround)
    const q=pick(road.path)
    let [x,y]=shift(q,jitter(road.w*.42),jitter(road.w*.46))
    if(Math.abs(x-centre(y))<spread(y)+4)continue
    later(y+1,()=>{
      const v=rand(.74,1.25)
      oval([x+3,y],5*v,1.6*v,ink,.5)
      stroke([x,y],[x+.6,y-9*v],ink,2.5*v)
      outline([[x,y-9*v],[x-3.1*v,y-1*v],[x+2.7*v,y-1.6*v]],pick(['#a15e39','#5c6251','#86692e','#8d302e','#44586b']),.58)
      oval([x,y-9*v],1.46*v,1.8*v,'#c29c74')
      if (r()<.41)oval([x,y-10*v],2.2*v,1.05*v,wood)
    })
  }
  drawQueue.sort((a,b)=>a.y-b.y)
  for(const obj of drawQueue)obj.fn()
  glow([790,475],810,'#f99e37',.068)
  const dusk=ctx.createLinearGradient(0,0,0,900)
  dusk.addColorStop(0,'#9babab85');dusk.addColorStop(.24,'#88888414')
  dusk.addColorStop(.63,'#30282507');dusk.addColorStop(1,'#201e1e70')
  ctx.fillStyle=dusk;ctx.fillRect(0,0,W,H)
  const shade=ctx.createRadialGradient(785,472,260,785,468,920)
  shade.addColorStop(0,'#16252b00');shade.addColorStop(.7,'#16252b28');shade.addColorStop(1,'#11192383')
  ctx.fillStyle=shade;ctx.fillRect(0,0,W,H)
}
