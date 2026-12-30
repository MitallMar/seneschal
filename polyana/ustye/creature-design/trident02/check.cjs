// Checks for the drawing only. Does not simulate contact, elasticity or an imported mesh.
const F=require('./fold.js');
const assert=require('node:assert/strict');
const distance=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]));
const mm=x=>+x.toFixed(5);
function outline(b){
  let a=[],c=[];
  for(const [offset,len] of [[0,b.a],[b.a,b.b]]){
    if(!len)continue;
    for(let i=0;i<=len;i++){
      const d=offset+i,w=b.width(d);
      a.push(b.point(d,w));c.push(b.point(d,-w));
    }
  }
  return a.concat(c.reverse());
}
function margin(b){
 let xMin=Infinity, xMax=Infinity, uEnd=Infinity;
 for(const [x,u] of outline(b)){
   xMin=Math.min(xMin,x-6);
   xMax=Math.min(xMax,F.edge(u)-x);
   uEnd=Math.min(uEnd,347-u);
   if(u<0)return [-Infinity,-Infinity,-Infinity];
 }
 return [xMin,xMax,uEnd].map(mm)
}
let err=0,maxReach=[0,0,0],minX=Infinity,minCover=Infinity;
const stowed=F.pose(0,1).blades.map(margin);
assert(stowed.flat().every(m=>m>0));
for(let dir=0;dir<=1;dir++){
 let last=null;
 for(let step=0;step<=1000;step++){
   let t=step/1000,p=F.pose(dir,t),opp=F.pose(1-dir,1-t);
   const shift=distance([F.root,0],p.wrist);
   assert(Math.abs(shift-56)<1e-8);
   assert(!last||Math.abs(last.lid-p.lid)<.01);
   p.blades.forEach((b,j)=>{
    assert(distance(b.tip,opp.blades[j].tip)<1e-7);
    err=Math.max(err,Math.abs(distance([...b.base,0],b.knee)-b.a),Math.abs(distance(b.knee,b.tip)-b.b));
    maxReach[j]=Math.max(maxReach[j],b.tip[2]);
    assert(!last||distance(last.blades[j].tip,b.tip)<6);
    if(p.lid<1){
      assert(Math.abs(b.bend-b.back)<1e-8&&Math.abs(p.yaw-90)<1e-8);
      minCover=Math.min(minCover,...margin(b));
    }
    if(b.tip[2]>10){
      assert(p.lid===1&&Math.abs(p.yaw-26)<1e-6);
      // Maximum moving elytron x in our drawing is below 175 mm.
      minX=Math.min(minX,b.tip[0]);
    }
   });
   assert(p.blades[2].bend===0);
   last=p;
 }
}
assert(err<1e-8);
const lid=F.pose(0,1);
const bare=F.pose(0,0);
const b=lid.blades[0];
// Unfold the distal segment in the stored orientation, keeping the wrist fixed.
const wrong={...b,point:(d,q=0)=>[b.base[0]+d*F.cos(b.bearing)-q*F.sin(b.bearing),
 b.base[1]+d*F.sin(b.bearing)+q*F.cos(b.bearing),0]};
const outside=wrong.point(b.a+b.b)[1]-347;
assert(outside>160 && margin(wrong)[2]<0);
const timing=F.keys.map((keys,dir)=>keys.map(([t,label])=>{
 let p=F.pose(dir,t);
 return {label,t,seconds:mm(t*F.duration[dir]),frame60:Math.round(t*F.duration[dir]*60),
  yaw:mm(p.yaw),lid:mm(p.lid*71),bearings:p.blades.map(b=>mm(b.bearing)),
  bends:p.blades.map(b=>mm(b.bend)),heights:p.blades.map(b=>mm(b.tip[2]))};
}));
console.log(JSON.stringify({samples:2002,maxLengthError:err,initialSpan_mm:mm(bare.span),
   stowed, minCover, unfoldedOvershoot_mm:mm(outside),maxReach_mm:maxReach.map(mm),
   minTipXWhenRaised10_mm:mm(minX),timing},null,2));
