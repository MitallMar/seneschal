const fs=require('node:fs'),path=require('node:path');
const dir=process.argv[2]||'C:/Polyana/Dolya/art/Strata01/Etude/kits';
// This reader targets the static, single-primitive GLBs shipped with Strata01.
const rocks=fs.readdirSync(dir).filter(x=>/^r\d\d\.glb$/.test(x)).sort();
const pop=n=>{n=n-((n>>>1)&0x55555555);n=(n&0x33333333)+((n>>>2)&0x33333333);return (((n+(n>>>4))&0x0F0F0F0F)*0x01010101)>>>24};
const N=192;
function parse(file,ax=1,ay=1,az=1,lean=0,depth=0){
 const f=fs.readFileSync(path.join(dir,file)),n=f.readUInt32LE(12),j=JSON.parse(f.toString('utf8',20,20+n)),m=j.meshes[0].primitives[0];
 function arr(i,k,T){
  const a=j.accessors[i],b=j.bufferViews[a.bufferView]; if(b.byteStride||b.buffer||a.componentType!==(k===1?5125:5126))throw Error(file);
  return new T(f.buffer,f.byteOffset+28+n+(b.byteOffset||0)+(a.byteOffset||0),a.count*k);
 }
 if(j.nodes.length!==1||j.nodes[0].matrix||j.nodes[0].rotation||j.nodes[0].translation||j.nodes[0].scale)throw Error('node');
 const v=arr(m.attributes.POSITION,3,Float32Array),inds=arr(m.indices,1,Uint32Array),faces=[];
 const cs=Math.cos(lean*Math.PI/180),sn=Math.sin(lean*Math.PI/180);
 for(let i=0;i<v.length;i+=3){const x=v[i]*ax,y=v[i+1]*ay;v[i]=x*cs-y*sn;v[i+1]=x*sn+y*cs-depth;v[i+2]*=az;}
 // Clip each face to the nominal floor of the exported rock.
 for(let i=0;i<inds.length;i+=3){
  let j=inds[i+2]*3,pts=[];
  for(let l=0;l<3;l++){let k=inds[i+l]*3;
   if((v[j+1]<0)!=(v[k+1]<0)){let t=v[j+1]/(v[j+1]-v[k+1]);pts.push([v[j]+(v[k]-v[j])*t,0,v[j+2]+(v[k+2]-v[j+2])*t])}
   if(v[k+1]>=0)pts.push([v[k],v[k+1],v[k+2]]);
   j=k;
  }
  for(let k=2;k<pts.length;k++)faces.push(...pts[0],...pts[k-1],...pts[k]);
 }
 return new Float32Array(faces)
}
function project(v,angle,pitch,scale){
 const c=Math.cos(angle)*scale,s=Math.sin(angle)*scale,u=Math.cos(pitch)*scale,w=Math.sin(pitch),p=new Float32Array(v.length/3*2);
 let minX=Infinity,minY=Infinity,maxX=-Infinity,maxY=-Infinity;
 for(let i=0,k=0;i<v.length;i+=3){
  const x=v[i]*c+v[i+2]*s,y=-v[i+1]*u+(-s*v[i]+c*v[i+2])*w;
  p[k++]=x;p[k++]=y;minX=Math.min(minX,x);maxX=Math.max(maxX,x);minY=Math.min(minY,y);maxY=Math.max(maxY,y);
 }
 const mag=144/Math.max(maxX-minX,maxY-minY);
 minX*=mag;maxX*=mag;minY*=mag;maxY*=mag;for(let i=0;i<p.length;i++)p[i]*=mag;
 if(Math.max(maxX-minX,maxY-minY)>N-2)throw Error('overflow');
 const mask=new Uint32Array(N*N/32),sx=(N-minX-maxX)/2,sy=(N-minY-maxY)/2;
 for(let i=0;i<p.length;i+=6){
   let a=p[i]+sx,b=p[i+1]+sy,c=p[i+2]+sx,d=p[i+3]+sy,e=p[i+4]+sx,f=p[i+5]+sy;
   if(b>d){let h=a;a=c;c=h;h=b;b=d;d=h}
   if(d>f){let h=c;c=e;e=h;h=d;d=f;f=h}
   if(b>d){let h=a;a=c;c=h;h=b;b=d;d=h}
   for(let y=Math.ceil(b);y<f;y++){
      let m=a+(e-a)*(y-b)/(f-b),n=y<d?a+(c-a)*(y-b)/(d-b):c+(e-c)*(y-d)/(f-d);
      let stop=y*N+Math.max(m,n);
      for(let x=y*N+Math.ceil(Math.min(m,n));x<stop;x++)mask[x>>5]|=1<<(x&31);
   }
 }
 return mask;
}
function diff(a,b){
 let v=0,t=0;
 for(let i=0;i<a.length;i++){v+=pop(a[i]^b[i]);t+=pop(a[i]|b[i])}
 return v/t;
}
// Start at zero yaw, then greedily retain the farthest uncovered view.
function distinct(masks,eps){
 const out=[0];let dist=masks.map(x=>1);
 while(true){
  const p=masks[out.at(-1)];
  dist=dist.map((v,i)=>Math.min(v,diff(p,masks[i])));
  const max=Math.max(...dist);if(max<eps)return out;out.push(dist.indexOf(max))
 }
}


// Measure a shape after centering and rescaling its longest projected side.
// All 24 angles are sampled at a 54 degree elevation.
const poses=[[],[1.23,.84,.86,18,.27],[.84,1.22,1,-17,.16]];
if(rocks.length!==27)throw Error('Expecting 27 original meshes');
const summary=[];
for(let file of rocks){
 const masks=[];
 const counts=[];
 for(let params of poses){
  const vertices=parse(file,...params);
  if(!params.length){
    const first=project(vertices,0,54*Math.PI/180,1);
    if(diff(first,project(vertices,2*Math.PI,54*Math.PI/180,1))>.001 ||
       diff(first,new Uint32Array(first.length))!==1)throw Error('Mask controls');
  }
  for(let n=0;n<24;n++) masks.push(project(vertices,n*Math.PI/12,54*Math.PI/180,1));
  if(masks.length===48)continue;
  for(let eps of [.15,.20]) counts.push(distinct(masks,eps).length);
 }
 summary.push(counts);
 console.log(file,counts);
}
for (const kind of [0,1,2,-1]){
 const rows=kind<0 ? summary : summary.slice(kind*9,kind*9+9);
 const medians=rows[0].map((_,i)=>rows.map(r=>r[i]).sort((a,b)=>a-b)[(rows.length-1)/2]);
 console.log(['limestone','sandstone','basalt'][kind]||'all',medians);
}
