// Matched studio frames. Retain the rig, scene, lights, camera and the renderer of Trident13.
// For the second exposure use the real glTF materials and UVs, no V2 shader.
const fs=require('node:fs'),path=require('node:path');
const esbuild=require(process.env.ESB||'esbuild'),three=process.env.THREEDIR;
const {fitting,hash}=require('./reference.cjs');
async function compare(file,glb,out,pass='native'){
 fs.mkdirSync(out);
 const code=esbuild.buildSync({stdin:{contents:`
   import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
   window.loadGLB=async s=>new GLTFLoader().parseAsync(Uint8Array.from(atob(s),x=>x.charCodeAt(0)).buffer,'');
 `,resolveDir:__dirname},alias:{three},bundle:true,write:false,format:'iife',minify:true,target:'es2020'}).outputFiles[0].text;
 await fitting(file,async p=>{
   await p.addScriptTag({content:code});
   const data=fs.readFileSync(glb);
   console.log(hash(data));
   await p.evaluate(()=>{window.encoded=''});
   for(let i=0;i<data.length;i+=6000000)await p.evaluate(s=>window.encoded+=s,data.subarray(i,i+6000000).toString('base64'));
   await p.evaluate(async pass=>{
     const g=await window.loadGLB(window.encoded);window.encoded='';
     const meshes={};
     g.scene.traverse(m=>{if(m.isSkinnedMesh)meshes[m.userData.label]=m});
     const pairs=[];
     for(const m of studio.changed){
       const part=meshes[m.userData.label],mat=part.material;
       if(!mat.name.startsWith('V2')||!mat.normalMap||!mat.clearcoatMap||!mat.emissiveMap)throw Error(mat.name);
       if(pass==='player'&&m.userData.label.startsWith('Cover')){
         mat.transmission=0;mat.transparent=true;mat.depthWrite=true;mat.forceSinglePass=true;
       }
       pairs.push([m,[m.geometry,m.trialMat,m.resinMat],[part.geometry,mat,m.resinMat?mat:null]]);
     }
     window.compare=(mode,pose,az,el,cave,w,h)=>{
       for(const entry of pairs){
         const m=entry[0];[m.geometry,m.trialMat,m.resinMat]=entry[mode+1];
       }
       studio.set({skin:3,pose,cam:'',az,el,cave});
       return studio.render(3,pose,w,h,studio.frame(az,el)).toDataURL().split(',')[1];
     };
   },pass);
   const views=[
     ['Rest',0,.79,.72,false],['Spread',1,.21,.29,false],
     ['Dusk',1,-.65,.59,true],['Dome',0,-.54,.51,false],
     ['Lining',1,2.89,.44,false],['Front',0,.015,.18,false],
     ['Back',0,.02,1.35,false],['Shade',1,-1.23,.11,true]
   ];
   for(const [name,...opts] of views){
     for(const mode of [0,1]){
       const buf=await p.evaluate(params=>window.compare(...params),[mode,...opts,1100,890]);
       fs.writeFileSync(path.join(out,name+mode+'.png'),Buffer.from(buf,'base64'),{flag:'wx'});
     }
     console.log(name);
   }
   fs.writeFileSync(path.join(out,'views.json'),JSON.stringify({sha:hash(data),views,pass}),{flag:'wx'});
 });
}
compare(...process.argv.slice(2)).catch(e=>{console.error(e);process.exitCode=1});
