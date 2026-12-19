import {selfTest,demo} from './test.mjs';
function ok(x,msg){if(!x)throw Error(msg)}
let tests=selfTest();
ok(Array.isArray(tests)&&tests.every(t=>typeof t==='string')&&new Set(tests).size>=12,'12 tests');
function dist(a,b){return Math.hypot(...a.map((v,i)=>v-b[i]))}
let checks=[];
for(let options of [{},{reverse:true},{angle:0.369,dx:0.213,dz:-0.172,count:4},{reverse:true,angle:-0.61,dx:0.711,dz:0.43,count:2}]){
 const n=options.count||3,m=demo(options),tag=JSON.stringify(options);
 ok(m && m.triangles.length && m.route.length>=2 && m.rope.length==2 && m.party.length===n,'missing route '+tag);
 let frames=m.frames, min=Infinity, top=0;
 ok(frames.length>10&&frames[0].t===0,'frames');
 for(let [k,{t,p}] of frames.entries()){
   ok(p.length===n && p.every(a=>a.length===3&&a.every(Number.isFinite)),'invalid coordinates');
   for(let i=0;i<n;i++){
     if(k){
       const dt=t-frames[k-1].t;
       ok(dt>0&&dt<=.10001,'dt '+dt);
       top=Math.max(top,dist(p[i],frames[k-1].p[i])/dt);
     }
     for(let j=0;j<i;j++) min=Math.min(min,dist(p[i],p[j]));
   }
 }
 ok(min>=.5999,'overlap, min '+min+' '+tag);
 ok(top<10,'jump, speed '+top+' '+tag);
 for(let i=0;i<n;i++)ok(dist(frames[0].p[i],frames.at(-1).p[i])>4,'did not move');
 checks.push({options,min,top,seconds:frames.at(-1).t});
}
ok(demo({width:.45})===null,'too narrow');
console.log(JSON.stringify({tests,checks}));
