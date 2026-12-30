// Reuse the flight cameras and controls, add an inspection camera and the fitting lights.
// No surface generation code is included. Only the embedded GLB supplies the finish.
const fs=require('node:fs'),path=require('node:path');
const esbuild=require(process.env.ESB||'esbuild'),three=process.env.THREEDIR;
const [src,out,study]=process.argv.slice(2);
const book=JSON.parse(fs.readFileSync(path.join(src,'model.json'),'utf8'));
if(!['Trident14','Trident15','Trident16'].includes(book.stem))throw Error('Incorrect model');
const pulse=book.stem==='Trident16'?require('../trident16/player.cjs'):null;
const buf=fs.readFileSync(study?path.join(study,'Sting.glb'):path.join(src,book.stem+'.glb'));
if(study){
 const trial=JSON.parse(fs.readFileSync(path.join(study,'study.json'),'utf8'));
 if(trial.source!==book.sha)throw Error('Incorrect study');
 book.sha=trial.sha;
}
const raw={sha:require('node:crypto').createHash('sha256').update(buf).digest('hex'),data:buf.toString('base64'),
           lengths:book.clips,target:book.target,hit:book.hit,beat:book.beat};
if(book.rawTip!=null)raw.tip=book.rawTip;
if(pulse)raw.previous=JSON.parse(fs.readFileSync(path.join(src,'before.json'),'utf8'));
if(raw.sha!==book.sha||book.beat!==6)throw Error('Incorrect GLB');
const base=path.join(__dirname,'../trident10');
const read=f=>fs.readFileSync(path.join(base,f),'utf8');
function change(s,from,to){
 if(s.split(from).length!==2)throw Error('Check flight version: '+from);
 return s.replace(from,()=>to);
}
let stage=read('stage.js');
stage="import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';\n"+stage;
stage=change(stage,'const cams={','const cams={shell:[.449,.488,.748,1.068],');
stage=change(stage,'smooth(58,77,f)','smooth(56,68,f)');
stage=change(stage,'smooth(34,54,f)','smooth(41,54,f)');
stage=change(stage,'add(V(0,.30,-.13))','add(V(0,.328,-.13))');
stage=change(stage,'const world=courtyard(scene,target);',`
 const world=courtyard(scene,target);
 const room=new RoomEnvironment(r),pmrem=new T.PMREMGenerator(r);
 const environment=pmrem.fromScene(room,.035).texture;room.dispose();pmrem.dispose();
 const keyLight=new T.DirectionalLight(),blue=new T.DirectionalLight(0xb7e6ff),reflect=new T.DirectionalLight(0xffe6c6);
 const sky=new T.HemisphereLight(0xfffffa,0xe0c7a6);
 keyLight.position.set(-2.2,3.8,2.1);blue.position.set(1,2,-3);reflect.position.set(3.2,-1.,2.8);
 scene.add(keyLight,blue,reflect,sky);`);
stage=change(stage,'m.frustumCulled=false;',`
     // Use the baked opacity of the same rim to avoid a whole extra transmission
     // render pass over the courtyard. Keep depth writes for opaque plate pixels.
     if(m.userData.label.startsWith('Cover')){
       m.material.transmission=0;m.material.transparent=true;
       m.material.depthWrite=true;m.material.forceSinglePass=true;
     }
     m.frustumCulled=false;`);
stage=change(stage,'scene.background.set(state.light?0x344351:0xe4ddca);',`
   const close=state.cam==='shell';
   world.group.visible=!close;
   for(const lamp of [sun,hemi,rim,fill])lamp.visible=!close;
   for(const lamp of [keyLight,blue,reflect,sky])lamp.visible=close;
   keyLight.color.set(state.light?0xf9b667:0xfff1de);keyLight.intensity=state.light?.95:1.9;
   blue.intensity=state.light?2.45:1.72;reflect.intensity=state.light?.45:.74;
   sky.color.set(state.light?0xb7d2ef:0xfffffa);sky.intensity=state.light?.49:.89;
   scene.environment=close?environment:null;
   for(const mesh of Object.values(parts)){
     mesh.material.envMapIntensity=mesh.material.name.startsWith('V2')?(state.light?.26:.37):.27;
     if(mesh.userData.label.startsWith('Membrane'))mesh.material.emissiveIntensity=close?1:1.25;
   }
   scene.background.set(close?(state.light?0x293941:0xfaf5e8):(state.light?0x344351:0xe4ddca));`);
stage=change(stage,"aim.y+=.063;aim.z-=.03;",`
     aim.y+=state.cam==='shell'?(key==='Takeoff'?-.025+.113*smooth(0,20,f):key==='Dive'?.058+.030*(1.-smooth(10,31,f)+smooth(61,95,f)):.088):.063;
     aim.z-=.03;`);
stage=change(stage,"$('caption').textContent=tactical?",`
   $('caption').textContent=state.cam==='shell'&&!state.trail?'В2 · Сколы      /      10 взмахов в секунду':tactical?`);
stage=change(stage,"else set({clip,f:0,run:true,loop:clip!=='Takeoff',...(state.cam==='strike'||clip==='Hover'&&state.cam==='wide'?{cam:'follow'}:{})});",
 `else set({clip,f:0,run:true,loop:clip!=='Takeoff',cam:clip==='All'?'wide':clip==='Dive'?'strike':clip==='Hover'?'shell':'follow',angle:0});`);
stage=change(stage,"size();set({cam:'wide'});",study||book.stem==='Trident15'?
 "size();set({cam:'strike',clip:'Dive',f:56,speed:.25});":"size();set({cam:'shell'});");
if(pulse)stage=pulse.stage(stage,change);
const code=esbuild.buildSync({stdin:{contents:stage,resolveDir:base},alias:{three},bundle:true,
 write:false,format:'iife',minify:true,target:'es2020'}).outputFiles[0].text;
let page=read('index.html').replace('M4 &nbsp; / &nbsp; 10','M4 &nbsp; / &nbsp; 14')
 .replace('Трезубец · полёт</h1>','Трезубец · В2 «Сколы»</h1>')
 .replace('Пикировщик M4 · полёт Трезубца','Пикировщик M4 · В2 «Сколы»')
 .replace('<button data-cam="wide">','<button data-cam="shell">Панцирь</button><button data-cam="wide">')
 .replace('max-width:1250px','max-width:1390px').replace('max-width:1060px','max-width:1170px');
if(book.stem==='Trident15')page=page.replace('M4 &nbsp; / &nbsp; 14','M4 &nbsp; / &nbsp; 15')
 .replace('Трезубец · В2 «Сколы»','В2 · Жало вперёд')
 .replace('Пикировщик M4 · В2 «Сколы»','Пикировщик M4 · Жало вперёд');
if(study)page=page.replace('Трезубец · В2 «Сколы»','Жало · вынос на 22 мм')
 .replace('Пикировщик M4 · В2 «Сколы»','Пикировщик M4 · проба жала');
if(pulse)page=pulse.page(page);
const lic=fs.readFileSync(path.join(three,'LICENSE'),'utf8');
page=page.replace('<!--PROGRAM-->',()=>'<script>const RAW='+JSON.stringify(raw)+';\n'+code.replace(/<\/script/gi,'<\\/script')+'</script>\n<!--\n'+lic+'\n-->');
fs.writeFileSync(out,page,{flag:'wx'});
console.log(path.basename(out),fs.statSync(out).size,raw.sha.slice(0,12));
