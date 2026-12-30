// Author in millimetres on the closed animal. The rest coordinates travel with the skin.
// In particular, the border follows the seam between the two patches of a cover.
import * as T from 'three';
const V=()=>new T.Vector3(),smooth=(a,b,x)=>T.MathUtils.smoothstep(x,a,b);
const key=(a,i)=>[a.getX(i),a.getY(i),a.getZ(i)].map(x=>Math.round(x*1e6)).join('/');
function border(outside,inside){
 const a=outside.geometry.attributes.position,b=inside.geometry.attributes.position;
 const inner=new Set(Array.from({length:b.count},(_,i)=>key(b,i)));
 const edge=new Map();
 for(let i=0;i<a.count;i++){
   const k=key(a,i);
   if(inner.has(k))edge.set(k,i);
 }
 if(edge.size<100)throw Error('Не найдена граница створки');
 return new Float32Array([...edge.values()].flatMap(i=>[a.getX(i),a.getY(i),a.getZ(i)]));
}
function distance(x,y,z,edge){
 let best=.04**2;
 for(let j=0;j<edge.length;j+=3){
   const dx=edge[j]-x,dy=edge[j+1]-y,dz=edge[j+2]-z;
   best=Math.min(best,dx*dx+dy*dy+dz*dz);
 }
 return Math.sqrt(best)*1000;
}
// Blur only the lighting normals on the selected plates. Weld UV splits by position
// for the filter, leaving vertex positions, original normals and all skin data intact.
function softNormals(geo,masks,inside){
 const a=geo.attributes.position,n=geo.attributes.normal,e=geo.index.array;
 const normals=n.array.slice();
 if(inside)return normals;
 const weld=new Map(),id=new Int32Array(a.count);id.fill(-1);
 const area=[];
 for(let i=0;i<a.count;i++){
   if(masks[3*i]<.001)continue;
   const k=key(a,i);
   if(!weld.has(k)){weld.set(k,area.length);area.push(new T.Vector3())}
   id[i]=weld.get(k);area[id[i]].add(V().fromBufferAttribute(n,i));
 }
 const m=area.length,neighbours=Array.from({length:m},()=>new Set());
 for(let i=0;i<e.length;i+=3)for(let k=0;k<3;k++){
   let c=id[e[i+k]],d=id[e[i+(k+1)%3]];
   if(c<0||d<0||c===d)continue;
   neighbours[c].add(d);neighbours[d].add(c);
 }
 let p=area.map(v=>v.normalize());
 for(let pass=0;pass<14;pass++){
   const next=p.map((v,i)=>{
     const q=v.clone().multiplyScalar(2.4);
     for(const j of neighbours[i]){
       const f=smooth(.52,.945,v.dot(p[j]));
       q.addScaledVector(p[j],f);
     }
     return q.normalize();
   });
   p=next;
 }
 for(let i=0;i<a.count;i++)if(id[i]>=0){
   const old=V().fromBufferAttribute(n,i);
   old.lerp(p[id[i]],masks[3*i]*.95).normalize().toArray(normals,3*i);
 }
 return normals;
}
const pars=`
varying vec3 vCarapace;
varying vec3 vCoords;
uniform float styleID;
float grain(vec3 p){
 p=fract(p*.1031);p+=dot(p,p.yzx+33.33);
 return fract((p.x+p.y)*p.z);
}
float noise3(vec3 p){
 vec3 cell=floor(p),u=fract(p);u=u*u*(3.-2.*u);
 vec3 a=vec3(1.,0.,0.);
 return mix(mix(mix(grain(cell),grain(cell+a),u.x),
                mix(grain(cell+a.yxz),grain(cell+a+a.yxz),u.x),u.y),
            mix(mix(grain(cell+a.zyx),grain(cell+a+a.zyx),u.x),
                mix(grain(cell+a.yxz+a.zyx),grain(cell+1.),u.x),u.y),u.z);
}
float detail(vec3 p){
 return .55*noise3(p)+.275*noise3(2.03*p+19.2)+.125*noise3(p*4.01-3.)+.05*noise3(p*8.15);
}
${RAW.mineral?.pars||''}
`;
const pigment=`
float shellMix=vCarapace.x;
float redEye=smoothstep(.018,.062,diffuseColor.r-3.6*diffuseColor.g);
shellMix*=1.-redEye;
float invertSide=step(1.5,vCarapace.z);
float hood=1.-step(.5,vCarapace.z);
vec3 pos=vCoords;
pos.x=abs(pos.x);
float mottled=detail(pos*.052);
float wash=detail(pos*.017+9.);
float fine=noise3(pos*.68);
float facing=clamp(dot(normalize(nonPerturbedNormal),normalize(vViewPosition)),0.,1.);
float sidelight=smoothstep(.02,.91,1.-facing);
float curve=pos.x+.012*pos.z+.000117*pos.z*pos.z+4.*wash+.18*pos.y;
float line=pow(.5+.5*cos(curve*.84+1.6*mottled),9.)*(1.-smoothstep(.7,2.4,fwidth(curve)));
float smallspot=smoothstep(.69,.86,noise3(pos*.34+1.));
float pore=1.-.28*smallspot-.18*line;
float val=dot(diffuseColor.rgb,vec3(.21,.72,.07));
float relief=clamp(.65+.77*smoothstep(.007,.16,val),.67,1.35);
float shade=(.85+.22*mottled+.13*fine)*pore;
float edgeDist=vCarapace.y;
float borderBand=1.-smoothstep(1.1,4.2,edgeDist);
float ridge=1.-smoothstep(.2,1.55,abs(edgeDist-5.));
float flank=smoothstep(0.,135.,pos.x);
vec3 ink=vec3(0.);
vec3 glow=vec3(0.);
float rough=.35,metal=.12,detailWeight=.42,coat=.35;
if(styleID<1.5){
 // Deep blue-black, satin at the roots and an unbroken cool reflection on the dome.
 ink=mix(vec3(.002,.003,.011),vec3(.011,.033,.084),.43*wash+.28*mottled+.15*flank);
 ink=mix(ink,vec3(.036,.104,.18),.58*sidelight);
 ink*=shade*mix(1.,relief,.30);
 ink=mix(ink,vec3(.12,.22,.276),.25*ridge+.28*borderBand);
 ink=mix(ink,vec3(.017,.029,.048),invertSide*.76);
 rough=.23+.088*mottled+.056*line+.11*invertSide;
 metal=.33+.10*wash;coat=.24;detailWeight=.13;
}else if(styleID<2.5){
 // A continuous teal to indigo to plum ramp with the view angle, not a painted stripe.
 float turn=clamp(.93*(1.-facing)+.13*flank+.19*(wash-.5)+.055*(mottled-.5),0.,1.);
 ink=mix(vec3(.008,.165,.078),vec3(.004,.166,.155),smoothstep(.02,.24,turn));
 ink=mix(ink,vec3(.011,.041,.135),smoothstep(.215,.47,turn));
 ink=mix(ink,vec3(.110,.018,.169),smoothstep(.43,.68,turn));
 ink=mix(ink,vec3(.215,.036,.138),smoothstep(.71,.96,turn));
 ink*=shade*mix(1.,relief,.34)*(.84+.23*wash);
 ink=mix(ink,vec3(.036,.16,.124),.3*borderBand+.19*ridge);
 ink=mix(ink,vec3(.021,.017,.041),invertSide*.74);
 rough=.25+.075*wash+.06*line+.1*invertSide;
 metal=.39;coat=.275;detailWeight=.14;
}else{
 // A dark mineral shell with ochre inclusions and a narrow resin-coloured edge.
 float dust=detail(pos*.115+4.);
 float fleck=smoothstep(.545,.705,.57*mottled+.43*dust);
 float flake=smoothstep(.54,.65,detail(pos*.029+17.)+.15*(mottled-.5));
 float ore=smoothstep(.65,.8,mottled*.45+dust*.55);
 ink=mix(vec3(.014,.019,.022),vec3(.085,.096,.092),smoothstep(.29,.72,wash));
 ink=mix(ink,vec3(.112,.087,.055),.56*flake);
 ink=mix(ink,vec3(.205,.159,.087),.54*fleck+.25*ore);
 ink*=mix(1.,relief,.72)*shade;
 ink=mix(ink,vec3(.068,.025,.01),invertSide*.63);
 float width=3.+10.*mottled+2.7*wash;
 float resin=1.-smoothstep(width*.05,width,edgeDist+4.4*(dust-.43));
 resin*=.68+.26*noise3(pos*.12);
 vec3 amber=mix(vec3(.25,.055,.005),vec3(.59,.199,.025),borderBand);
 ink=mix(ink,amber*(.32+.7*wash+.20*fine),resin);
 glow=vec3(.33,.093,.003)*resin*(.19+.93*sidelight);
 diffuseColor.a*=1.-.40*resin*(1.-hood);
 rough=mix(.405+.125*mottled,.265,resin);
 metal=.09;coat=.18+.24*resin;detailWeight=.58;
 ${RAW.mineral?.finish||''}
}
diffuseColor.rgb=mix(diffuseColor.rgb,ink,shellMix);
roughnessFactor=mix(roughnessFactor,rough,shellMix);
metalnessFactor=mix(metalnessFactor,metal,shellMix);
normal=normalize(mix(normal,nonPerturbedNormal,shellMix*(1.-detailWeight)));
totalEmissiveRadiance+=glow*shellMix;
`;
export function prepare(m,edge,setting){
 const tag=m.userData.label,hood=tag==='Body',inside=tag.startsWith('CoverInside');
 const geo=m.geometry,a=geo.attributes.position;
 const coord=new Float32Array(a.count*3),mask=new Float32Array(a.count*3);
 const bones=m.skeleton.bones,idx=geo.attributes.skinIndex,wt=geo.attributes.skinWeight;
 const point=V(),bind=V(),origin=m.skeleton.bones.find(x=>x.userData.label==='Thorax').getWorldPosition(V());
 for(let i=0;i<a.count;i++){
   bind.fromBufferAttribute(a,i);point.copy(bind);m.applyBoneTransform(i,point).sub(origin).multiplyScalar(1000);
   point.toArray(coord,3*i);
   let force=1,dist=40;
   if(hood){
     let rigid=0;
     for(let k=0;k<4;k++){
       const b=bones[idx.getComponent(i,k)].userData.label;
       if(['Thorax','Head','Neck'].includes(b))rigid+=wt.getComponent(i,k);
     }
     const ax=Math.abs(point.x);
     const lip=-18+ax*.77-ax*ax*.004;
     const h=point.y-lip*smooth(177,239,point.z);
     force=smooth(.58,.988,rigid)*smooth(-14,7,h);
     dist=Math.max(0,h);
   }else dist=distance(bind.x,bind.y,bind.z,edge);
   mask.set([force,dist,hood?0:inside?2:1],i*3);
 }
 geo.setAttribute('chitin',new T.BufferAttribute(mask,3));geo.setAttribute('restCoords',new T.BufferAttribute(coord,3));
 geo.setAttribute('softDir',new T.BufferAttribute(softNormals(geo,mask,inside),3));
 const mat=new T.MeshPhysicalMaterial();
 T.MeshStandardMaterial.prototype.copy.call(mat,m.material);
 mat.defines={STANDARD:'',PHYSICAL:''};
 mat.clearcoat=.32;mat.clearcoatRoughness=.28;
 mat.envMapIntensity=.57;
 mat.customProgramCacheKey=()=> 'M4-shell-12';
 mat.onBeforeCompile=shader=>{
   shader.uniforms.styleID=setting;
   shader.vertexShader='attribute vec3 chitin; attribute vec3 softDir; attribute vec3 restCoords; varying vec3 vCarapace; varying vec3 vCoords;\n'+shader.vertexShader
    .replace('#include <beginnormal_vertex>','#include <beginnormal_vertex>\nobjectNormal=softDir;')
    .replace('#include <begin_vertex>','#include <begin_vertex>\nvCarapace=chitin;vCoords=restCoords;');
   shader.fragmentShader=pars+shader.fragmentShader
    .replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\n'+pigment)
    .replace('#include <lights_physical_fragment>','#include <lights_physical_fragment>\nmaterial.clearcoat=coat*shellMix;material.clearcoatRoughness=.16+.43*rough;');
 };
 m.oldMat=m.material;m.trialMat=mat;
 if(!hood){
   const amber=mat.clone();
   amber.transparent=true;amber.depthWrite=true;
   amber.onBeforeCompile=mat.onBeforeCompile;
   amber.customProgramCacheKey=mat.customProgramCacheKey;
   m.resinMat=amber;
 }
}
export function armature(parts,setting){
 const affected=[parts.Body];prepare(parts.Body,null,setting);
 for(const side of ['.L','.R']){
   const a=parts['Cover'+side],b=parts['CoverInside'+side];
   const edge=border(a,b);
   for(const m of [a,b]){prepare(m,edge,setting);affected.push(m)}
 }
 return affected;
}
