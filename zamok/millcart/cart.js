// Będzin mill, a parked two-wheeled cart. Baku Psychoscript.
// Build dimensions in millimetres. +Y is the open end. World-aligned local axes.
const {sin,cos,PI,abs,min,max,sqrt}=Math,T=2*PI
const seq=(n,fn)=>Array.from({length:n},(_,i)=>fn(i))
const add=(a,b)=>a.map((x,i)=>x+b[i]), sub=(a,b)=>a.map((x,i)=>x-b[i])
const scale=(a,k)=>a.map(x=>x*k), lerp=(a,b,t)=>add(a,scale(sub(b,a),t))
const X=[1,0,0],Y=[0,1,0],Z=[0,0,1],down=[0,0,-1]
const cross=([x,y,z],[u,v,w])=>[y*w-z*v,z*u-x*w,x*v-y*u]
const unit=a=>scale(a,1/Math.hypot(...a))
const dirs=['WoodX','WoodY','WoodZ'],names=[...dirs,'Iron','Leather']
const mats=names.map(n=>D.materials.new(n))
let seed=1390
function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296-.5}
function axial(v){return v.map(abs).indexOf(max(...v.map(abs)))}
function basis(v){
 let w=unit(v),u=unit(cross(abs(w[2])>.94?[0,-1,0]:Z,w));return [u,cross(w,u)]
}
let all=[],part
function group(name,origin=[0,0,0]){
 part={name,origin,verts:[],faces:[],sizes:[],indices:[]}
 all.push(part)
}
function face(mat,v){part.sizes.push(v.length);part.indices.push(mat);part.faces.push(...v)}
function loft(mat,rings,closed=false){
 let n=rings[0].length,first=part.verts.length/3,m=rings.length
 for(let row of rings)for(let p of row)part.verts.push(...scale(sub(p,part.origin),.001))
 for(let i=0;i<m-(closed?0:1);i++){
  let a=first+i*n,b=first+(i+1)%m*n
  let id=typeof mat==='function'?mat(i):mat
  for(let j=0;j<n;j++){let k=(j+1)%n;face(id,[a+j,a+k,b+k,b+j])}
 }
 if(!closed){
  face(mat,seq(n,i=>first+n-1-i))
  face(mat,seq(n,i=>first+(m-1)*n+i))
 }
}
function section(c,u,v,x,y,b){
 b=min(x*.87,y*.87,b)
 return [[x-b,y],[-x+b,y],[-x,y-b],[-x,-y+b],[-x+b,-y],[x-b,-y],[x,-y+b],[x,y-b]].map(([i,j])=>add(c,add(scale(u,i),scale(v,j))))
}
function ellipse(c,u,v,r,k=16,phase=0){return seq(k,i=>add(c,add(scale(u,r*cos(phase+i*T/k)),scale(v,r*sin(phase+i*T/k)))))}
function shape(mat,c,w,profile,k=16,phase=0){
 let [u,v]=basis(w)
 loft(mat,profile.map(([distance,r])=>ellipse(add(c,scale(w,distance)),u,v,r,k,phase)))
}
function rod(mat,a,b,r,k=12){let w=sub(b,a);shape(mat,a,unit(w),[[0,r],[Math.hypot(...w),r]],k)}
function stud(c,w,r=6,mat=3){
 shape(mat,c,w,[[-2,r],[.25*r,r],[.68*r,.62*r],[.78*r,.25*r]],8,rnd())
}
function ring(mat,c,n,r,d,k=20,m=6){
 let [u,v]=basis(n)
 loft(mat,seq(k,i=>{
  let t=T*i/k,h=add(scale(u,cos(t)),scale(v,sin(t)))
  return ellipse(add(c,scale(h,r)),n,h,d,m)
 }),true)
}
function beam(c,sz,j=0,mat=null,b=4,n=6){
 let ax=axial(sz),w=[X,Y,Z][ax],u=[Y,X,X][ax],v=[Z,down,Y][ax]
 let long=sz[ax],x=sz[ax===0?1:0]/2,y=sz[ax===2?1:2]/2
 let phase=rnd()*T,dir=rnd()
 loft(mat??ax,seq(n+1,i=>{
  let t=i/n,h=j*sin(PI*t),r=add(c,scale(w,long*(t-.5)))
  let p=add(r,add(scale(u,h*.31*cos(4*t+phase)),scale(v,h*(.42*sin(7*t+phase)+dir))))
  let cut=(i===0||i===n)?min(b*.35,1):0
  return section(p,u,v,x+h*rnd()*.36-cut,y+h*rnd()*.55-cut,b*(1+.12*sin(7*t+phase)))
 }))
}
function plank(a,b,width,height,ch=4,mat=null){
 let w=sub(b,a),[u,v]=basis(w)
 loft(mat??axial(w),[a,b].map(c=>section(c,u,v,width/2,height/2,ch)))
}
const R=527, track=741
// Wheel: six separate felloes, slight dish, turned nave, staggered pins and tyre.
for(let s of [-1,1]){
 let c=[s*track,0,R],out=scale(X,s),spin=s<0?.21:.07
 group(s>0?'Wheel.L':'Wheel.R',c)
 function felloes(t,rad,x=0){return add(c,[s*x,rad*cos(t),rad*sin(t)])}
 function tang(t){return [0,-sin(t),cos(t)]}
 function radial(t){return [0,cos(t),sin(t)]}
 let fphase=spin-PI/12
 for(let j=0;j<6;j++){
  const theta=fphase+T*j/6
  let hw=35.8+rnd()*1.8
  loft(axial(tang(theta+PI/6)),seq(17,i=>{
   let a=theta+.0015+i*(PI/3-.003)/16
   return section(felloes(a,483.5),X,radial(a),hw,34.7+rnd()*1.1,4.2+rnd())
  }))
  for(let side of [-1,1]){
   loft(3,seq(5,i=>{let a=theta-.077+.0385*i
    return section(felloes(a,489,side*(hw+1.4)),X,radial(a),2.3,17,1.3)}))
   for(let f of [-1,1])stud(felloes(theta+f*.05,489,side*(hw+4)),scale(out,side),6.5)
  }
 }
 loft(3,seq(96,i=>{let a=i*T/96;return section(felloes(a,522),X,radial(a),37.2,5,1.55)}),true)
 for(let i=0;i<12;i++){
  let a=spin+i*T/12,w=radial(a),v=scale(tang(a),-1)
  let a0=rnd()
  loft(axial(w),[[89,27,24,5],[120,26,23.5,6],[150,22.5,22,8],[247,18.3,20,8],[375,16.9,19.5,7],[428,18.5,22,6],[461,18.5,22,5]].map(([r,x,y,d])=>{
   let p=add(felloes(a,r,16*(454-r)/365),scale(v,3*a0*sin(PI*(r-89)/372)))
   return section(p,X,v,x,y,d)}))
  stud(felloes(a,478,36),out,6,0)
 }
 shape(0,c,out,[[-112,75],[-104,81],[-71,82],[-51,95],[-21,109],[24,111],[47,107],[64,92],[77,86],[113,79],[120,71],[123,61]],28)
 for(let offset of [-91,81,109]){
  let r=offset<0?86:offset===81?89:83,d=offset===109?13:10
  shape(3,c,out,[[offset-d,r-2],[offset-d+1.5,r],[offset+d-1.5,r-1],[offset+d,r-3]],28)
 }
 for(let i=0;i<8;i++){
  let a=i*T/8+spin
  stud(felloes(a,82.5,111),radial(a),5)
 }
 shape(3,c,out,[[122,49],[128,49],[130,43]],24)
 shape(0,c,out,[[127,34],[162,34],[167,30]],16)
 let pin=unit([0,s*.14,1])
 shape(3,add(c,scale(out,144)),pin,[[-54,4],[-28,6],[40,6],[43,8]],10)
 ring(3,add(add(c,scale(out,144)),scale(pin,56)),out,15,4,16)
}
// Cross axle, sills, traverses and deck
group('Undercarriage')
beam([0,0,527],[1220,114,106],1)
rod(0,[-823,0,527],[823,0,527],41,16)
for(let s of [-1,1]){
 beam([s*556,0,527],[45,119,112],0,3,2,1)
 for(let y of [-1,1])stud([s*556,y*60,527],scale(Y,y),8)
}
for(let y of [-881,0,881]){
 beam([0,y,695],[1190,95,60],2)
 for(let s of [-1,1]){
  stud([s*595,y,695],scale(X,s),9,0)
  beam([s*424,y,660],[96,28,140],0,3,2,1)
 }
}
group('Deck')
let w0=-546
for(let i=0;i<8;i++){
 let w= i===7?546-w0:135.5+10*rnd()
 beam([w0+w/2,1+rnd()*4,742],[w,2026+9*rnd(),36],.95,1,2.4,11)
 for(let y of [-881,0,881])stud([w0+w/2+6*rnd(),y,759],Z,5.4)
 w0+=w+1.8
}

// The shafts continue under the body. A pair of feet carry the forward weight.
for(let s of [-1,1]){
 let sx=s*424
 group(s>0?'Shaft.L':'Shaft.R')
 let path=[[-2850,356,685,23,23],[-2838,356,685,26,26],[-2610,354,689,26,26],[-2440,356,695,28,29],[-2160,363,689,30,31],[-1900,375,670,32,34],[-1620,392,643,35,37],[-1380,406,635,37,39],[-1150,419,624,39,41],[-1020,424,622,40,43],[0,424,622,40,43],[1000,424,622,40,43]]
 loft(1,path.map(([y,x,z,w,h])=>section([s*x,y,z],X,down,w,h,7)))
 for(let [y,x,z,w,h,mat] of [[-2815,356,685,28,28,3],[-2520,355,692,30,31,4],[-2476,356,694,31,32,4],[-1610,393,644,38,40,3],[-1410,405,635,41,43,3],[-1270,412,630,44,46,3],[976,424,622,43,46,3]]){
  loft(mat,[-17,17].map(l=>section([s*x,y+l,z],X,down,w,h,7)))
  stud([s*(x+w),y,z],scale(X,s),6)
 }
 for(let i=0;i<15;i++){
  let h=29.2+.65*sin(2.1*i), x=356-2*i/14
  loft(4,[-7.6,-5.7,5.7,7.6].map((dy,j)=>{
   let r=h-((j===0||j===3)?2:0)
   let p=section([s*x,-2793+15*i+dy,685+.375*i],X,down,r,r,8)
   return p.map(([x,y,z])=>[x,y+(z-686)*.081,z])
  }))
 }
 plank([s*464,-1430,9],[s*464,-1330,634],59,62,7,2)
 beam([s*464,-1430,15],[72,79,30],0,3,2,1)
 beam([s*460,-1330,616],[91,82,86],0,3,4,1)
 stud([s*505,-1330,616],scale(X,s),13)
 plank([s*437,-1396,213],[s*421,-986,592],41,46,4,2)
 stud([s*495,-1395,202],scale(X,s),9)
 // Iron ties around bearing and block
 for(let y of [-62,62]){
  beam([sx,y,573],[77,12,186],0,3,2,1)
  stud([sx,y+7*Math.sign(y),616],scale(Y,Math.sign(y)),8)
 }
 beam([sx,0,478],[78,136,13],0,3,2,1)
}
// Farm rails with daylight between them, reinforcing pins and worn corner bands.
for(let s of [-1,1]){
 let out=scale(X,s)
 group(s>0?'Boards.L':'Boards.R')
 for(let [j,z,h] of [[0,815,113],[1,950,94],[2,1076,95],[3,1173,63]]){
  let x=526+j*2
  beam([s*x,2+rnd()*6,z],[31,2040+8*rnd(),h+3*rnd()],5.7,1,3.8,20)
 }
 for(let y of [-982,-458,451,982]){
  let end=1221+14*rnd()
  beam([s*569,y,(end+687)/2],[54,55,end-687],1.6,2,4.2,6)
  for(let z of [798,960,1078,1176])stud([s*596,y+5*rnd(),z+4*rnd()],out,7.8)
  for(let z of [717,end-23]){
   beam([s*569,y,z],[60,61,34],0,3,2,1)
   stud([s*599,y,z],out,5)
  }
  if(abs(y)>800){
   for(let z of [791,1148]){
    if(y>0&&z>1000)continue
    let d=Math.sign(y)
    beam([s*474,d*1019,z],[254,9,38],0,3,2,1)
    beam([s*596,d*986,z],[10,70,38],0,3,2,1)
    for(let i of [367,480,566])stud([s*i,d*1024,z],scale(Y,d),6)
   }
  }
  if(abs(y)>800){
   // Flat iron eyes for a rope
   beam([s*602,y,1102],[12,39,69],0,3,2,1)
   for(let zz of [1079,1125])stud([s*608,y,zz],out,5)
   ring(3,[s*620,y,1102],Y,14,5,16)
   ring(3,[s*629,y,1077],unit([s,0,.25]),26,4.5,20)
  }
 }
}
group('Headboard')
for(let [z,h] of [[812,104],[946,99],[1073,98],[1175,61]]){
 beam([0,-993,z],[1026,35,h],4,0,3,13)
}
for(let s of [-1,1]){
 beam([s*311,-1033,957],[49,45,506],1,2,3)
 for(let z of [812,951,1071,1175])stud([s*311,-1056,z],scale(Y,-1),7)
}
group('Threshold')
beam([0,991,797],[1034,49,74],2,0,4.5,14)
for(let i of [-235,235]){
 beam([i,1019,773],[36,9,105],0,3,2,1)
 for(let z of [745,806])stud([i,1024,z],Y,5)
}
// Final upload. Material slots maintain one object per wheel.
let count=0,triangles=0
for(let item of all){
 let mesh=D.meshes.new(item.name),o=D.objects.new(item.name,mesh);C.collection.objects.link(o)
 let positions=new Float32Array(item.verts)
 if(!positions.every(Number.isFinite))throw Error(item.name)
 await bulk.mesh_upload({object:o.name,positions,face_vertices:new Int32Array(item.faces),face_sizes:new Int32Array(item.sizes)})
 for(let mat of mats)mesh.materials.append(mat)
 mesh.polygons.foreach_set('material_index',new Int32Array(item.indices))
 o.location=scale(item.origin,.001)
 count+=item.verts.length/3
 triangles+=item.faces.length-item.sizes.length*2
}
if(triangles>75000)throw Error('Triangle budget: '+triangles)
await ba.session.save({path:params.path,copy:true})
return {vertices:count,objects:all.length,triangles}
