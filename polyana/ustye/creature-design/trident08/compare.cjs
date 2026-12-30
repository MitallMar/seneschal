// Temporary comparison of the very same animated GLB. Keep materials, lights and actions.
const fs=require('node:fs'),path=require('node:path');
const [src,folder]=process.argv.slice(2);
const save=(n,x)=>fs.writeFileSync(path.join(folder,n),x,{flag:'wx'});
const mesh=[null,...[1,2].map(n=>['.L','.R'].map(s=>fs.readFileSync(path.join(folder,'form'+n+s+'.bin')).toString('base64')))];
const js=fs.readFileSync(path.join(__dirname,'switch.js'),'utf8');
const esbuild=require(process.env.ESB||'esbuild');
const base=path.join(__dirname,'../trident07');
const text=fs.readFileSync(path.join(base,'stage.js'),'utf8');
const trial=text.replace('function draw(){',`let folded=[];
 function draw(){
   for(const [bone,baseRot] of folded)bone.quaternion.copy(baseRot);
   folded=[];`)
 .replace('asset.scene.updateMatrixWorld(true);',`
   if(state.form===1){
     const smooth=(a,b,t)=>{const u=Math.max(0,Math.min(1,(t-a)/(b-a)));return u*u*(3-2*u)};
     for(const side of ['.L','.R']){
       const f=state.clip==='Unfurl'||state.clip===(side==='.L'?'Left':'Right')?state.f:0;
       const amount=1-smooth(53,72,f)+smooth(142,171,f);
       for(const [family,degree] of [['PleatA',6],['PleatB',4]])for(const joint of ['.04','.05']){
         const bone=joints[family+joint+side];
         folded.push([bone,bone.quaternion.clone()]);
         bone.rotateX(amount*degree*Math.PI/180);
       }
     }
   }
   asset.scene.updateMatrixWorld(true);`);
if(!trial.includes('bone.rotateX(')||!trial.includes('folded=[]'))throw Error('Different viewer source');
let html=fs.readFileSync(path.join(base,'index.html'),'utf8');
const buf=fs.readFileSync(src);
const raw={sha:require('node:crypto').createHash('sha256').update(buf).digest('hex'),data:buf.toString('base64')};
if(raw.sha!=='9e985e792e8aaa387f036bb2a0fd66b1c25cdf20fd220e054a4de3f5f07f7047')throw Error('Use Trident07');
const code=esbuild.buildSync({stdin:{contents:trial,resolveDir:base},alias:{three:process.env.THREEDIR},bundle:true,
 write:false,format:'iife',minify:true,target:'es2020'}).outputFiles[0].text;
const lic=fs.readFileSync(path.join(process.env.THREEDIR,'LICENSE'),'utf8');
html=html.replace('<!--PROGRAM-->',()=>'<script>const RAW='+JSON.stringify(raw)+';\n'+code.replace(/<\/script/gi,'<\\/script')+'</script>\n<!--\n'+lic+'\n-->');
html=html.replace('Пикировщик M4 · Трезубец 07','Пикировщик M4 · глубина вырезов')
.replace('Трезубец · риг 07','Трезубец · перепонка')
.replace('Тело 61 см &nbsp; · &nbsp; 130 костей &nbsp; · &nbsp; 60 кадров/с','Примерка на риге 07')
.replace('<aside id="panel">','<aside id="panel"><section><h2>Глубина вырезов</h2><div class="grid" style="grid-template-columns:repeat(3,1fr)"><button data-form="0">Сейчас</button><button data-form="1">½</button><button data-form="2">⅕</button></div><p class="small" id="amount"></p></section>')
.replace('</body>',()=>'<script>const setting='+JSON.stringify(mesh)+';\n'+js+'</script></body>');
save('Compare.html',html);
