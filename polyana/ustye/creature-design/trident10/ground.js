import * as T from 'three';
const pi=Math.PI;
function pigment(n,paint){
 const c=document.createElement('canvas');c.width=c.height=n;
 const g=c.getContext('2d',{alpha:true});paint(g,n);
 const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=4;
 return tex;
}
function stone(){
 let seed=48891;const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
 const tex=pigment(1024,(g,N)=>{
   g.fillStyle='#b9b19a';g.fillRect(0,0,N,N);
   for(const n of [4,8,16,32,64,256,512]){
     const c=document.createElement('canvas');c.width=c.height=n;
     const ctx=c.getContext('2d'),a=ctx.createImageData(n,n);
     for(let i=0;i<n*n;i++){
       let v=Math.floor(rand()*255);
       a.data.set([v,v,v,255],i*4);
     }
     ctx.putImageData(a,0,0);g.globalAlpha=n===512?.085:.049;
     g.drawImage(c,0,0,N,N);g.globalAlpha=1;
   }
   for(let i=0;i<16500;i++){
     let x=N*rand(),y=N*rand();
     g.fillStyle=rand()<.4?'#3c372d16':'#ffffed1b';g.beginPath();g.ellipse(x,y,rand()*3.1,.35+rand()*.71,.6,0,2*pi);g.fill();
   }
   for(let x=0;x<N;x+=256)for(let y=0;y<N;y+=256){
     g.fillStyle=rand()<.38?'#3c372d08':'#fbefd610';g.fillRect(x,y,256,256);
     g.strokeStyle='#4b45394a';g.lineWidth=1.6;
     g.beginPath();g.roundRect(x+.6,y+.6,254.8,254.8,3+rand()*2);g.stroke();
     g.strokeStyle='#fff7e550';g.lineWidth=2;g.strokeRect(x+3,y+3,250,250);
     for(let k=0;k<8;k++){
       let ox=rand()>.5?0:256,oy=rand()>.5?0:256;
       g.fillStyle='#2e292317';g.beginPath();g.moveTo(x+ox,y+oy);g.lineTo(x+ox+(ox?1:-1)*-rand()*13,y+oy);g.lineTo(x+ox,y+oy+(oy?1:-1)*-rand()*13);g.fill();
     }
   }
 });
 tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.repeat.set(28,28);tex.offset.set(.125,.125);return tex;
}
function medallion(){
 return pigment(1024,(g,N)=>{
   g.translate(N/2,N/2);
   for(const [r,w,c] of [[455,9,'#51442f9c'],[444,4,'#e1c38bbf'],[422,30,'#31443db0'],[396,4,'#483b2d8c'],[355,2,'#483b2d6c'],[267,3,'#49372062'],[142,3,'#49372070']]){
     g.strokeStyle=c;g.lineWidth=w;g.beginPath();g.arc(0,0,r,0,pi*2);g.stroke();
   }
   for(let i=0;i<48;i++){
     g.rotate(pi/24);g.fillStyle='#e7d09ad1';g.fillRect(-2,414,4,16);
     if(i%6===0){
       g.fillStyle='#654827ac';g.beginPath();g.moveTo(0,290);g.lineTo(15,370);g.lineTo(0,399);g.lineTo(-15,370);g.fill();
     }
   }
 });
}
function trunk(){
 return pigment(512,(g,n)=>{
   g.fillStyle='#82583a';g.fillRect(0,0,n,n);
   for(let i=0;i<320;i++){
     const x=i*n/320;
     g.strokeStyle=i%4?'#e7be7045':'#39251594';g.lineWidth=.25+Math.sin(i*12)**2;
     g.beginPath();g.moveTo(x,0);g.bezierCurveTo(x+14*Math.sin(i/15),100,x-7,335,x,n);g.stroke();
   }
   g.strokeStyle='#24180985';g.lineWidth=3;
   for(let i=0;i<12;i++){g.beginPath();g.moveTo(i*n/12,0);g.lineTo(i*n/12,n);g.stroke()}
 });
}
export function courtyard(scene,hit){
 const group=new T.Group();scene.add(group);
 const make=(shape,mat,x,y,z,parent=group)=>{
   const m=new T.Mesh(shape,mat);parent.add(m);m.position.set(x,y,z);
   m.castShadow=true;m.receiveShadow=true;return m;
 };
 const physical=(color,metalness=.04,roughness=.86)=>new T.MeshStandardMaterial({color,metalness,roughness});
 const floor=make(new T.PlaneGeometry(112,112),new T.MeshStandardMaterial({map:stone(),roughness:.92}),0,0,0);
 floor.rotation.x=-pi/2;floor.castShadow=false;
 const disk=(size,x,z,mat,y=.001)=>{
   const u=make(new T.PlaneGeometry(size,size),mat,x,y,z);
   u.rotation.x=-pi/2;u.castShadow=false;return u;
 };
 const mark=medallion();
 for(const [size,z] of [[1.14,0],[.94,hit.z]]){
   disk(size,0,z,new T.MeshStandardMaterial({map:mark,transparent:true,opacity:.83,depthWrite:false,roughness:1}));
 }
 const shadow=pigment(256,(g,n)=>{
   const grad=g.createRadialGradient(n/2,n/2,0,n/2,n/2,n/2);
   grad.addColorStop(0,'#21160afa');grad.addColorStop(.38,'#20181090');grad.addColorStop(.75,'#1b140b21');grad.addColorStop(1,'#291d1000');
   g.fillStyle=grad;g.fillRect(0,0,n,n);
 });
 const ao=(size,x,z,opacity)=>{
   let a=disk(size,x,z,new T.MeshBasicMaterial({map:shadow,transparent:true,depthWrite:false,opacity}),.002);
   a.renderOrder=1;return a;
 };
 const spot=ao(.78,0,0,.7);ao(.93,hit.x,hit.z,.79);
 const pole=new T.Group();group.add(pole);pole.position.copy(hit);
 const brass=physical(0xb58a4d,.48,.42),iron=physical(0x3e4944,.48,.59),wood=physical(0x966843);
 const cyl=(a,b,h,y,m)=>make(new T.CylinderGeometry(a,b,h,48),m,0,y,0,pole);
 const stem=physical(0xffffff);stem.map=trunk();
 cyl(.142,.179,hit.y-.02,-hit.y*.5-.01,stem);
 cyl(.191,.204,.077,-hit.y+.0385,iron);
 cyl(.196,.196,.012,-hit.y+.078,brass);
 cyl(.161,.17,.047,-.128,iron);
 cyl(.177,.159,.05,-.067,brass);
 cyl(.182,.18,.042,-.028,iron);
 cyl(.169,.171,.016,-.009,brass);
 const cap=physical(0xb55026,.04,.68);
 cyl(.156,.158,.014,-.007,cap);
 for(const [r,r2] of [[.031,.055],[.092,.106],[.141,.148]]){
   const ring=make(new T.RingGeometry(r,r2,64),physical(0xf7dea5),0,.0001,0,pole);
   ring.rotation.x=-pi/2;ring.castShadow=false;
 }
 for(let j=0;j<10;j++){
   let k=pi*.2*j;
   make(new T.SphereGeometry(.009,10,6),brass,.165*Math.sin(k),-.13,.165*Math.cos(k),pole);
 }
 // Scale reference only, off the attack path, visible in the tactical views.
 const scale=new T.Group();scale.position.set(1.95,0,1.05);group.add(scale);
 const clay=physical(0x324a4a),cloth=physical(0x475e5c),trim=physical(0x967447);
 const arm=(a,b,r,mat)=>{
   const x=new T.Vector3(...a),y=new T.Vector3(...b);
   const v=y.clone().sub(x);
   const m=make(new T.CylinderGeometry(r*.82,r,v.length(),10),mat,...x.add(y).multiplyScalar(.5).toArray(),scale);
   m.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),v.normalize());
 };
 for(const s of [-1,1]){
   arm([s*.092,.867,0],[s*.14,.47,0],.09,clay);arm([s*.14,.47,0],[s*.154,.05,.025*s],.069,clay);
   arm([s*.218,1.402,0],[s*.292,1.12,-.05],.069,cloth);arm([s*.292,1.12,-.05],[s*.235,.9,.09],.063,clay);
   make(new T.BoxGeometry(.115,.087,.24),clay,s*.154,.044,.05+.025*s,scale);
 }
 make(new T.CylinderGeometry(.215,.248,.42,12),cloth,0,.91,0,scale).scale.z=.64;
 make(new T.CylinderGeometry(.227,.177,.42,12),cloth,0,1.26,0,scale).scale.z=.59;
 make(new T.CylinderGeometry(.196,.196,.08,12),trim,0,1.084,0,scale).scale.z=.7;
 make(new T.SphereGeometry(.139,18,14),clay,0,1.611,0,scale);
 return {spot,pole,cap,scale,group};
}
