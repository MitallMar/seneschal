// Bundle the local copy of Three.js, retaining its MIT notice. No runtime server.
const fs=require('fs'),p=require('path'),crypto=require('crypto');
const [out,deps,actor]=process.argv.slice(2);
const read=name=>JSON.parse(fs.readFileSync(p.join(out,name),'utf8'));
const report=read('report.json'),geometry=read('geometry.json');
const data=p.join(out,'data');
fs.mkdirSync(data,{recursive:true});
for(const k of ['steel','special','steel_lod','special_lod','raw','raw_lod','actor']){
  const name=(k.startsWith('raw')?'':'coat/')+k+'.glb';
  const bytes=fs.readFileSync(k==='actor'?actor:p.join(out,name));
  const sha=crypto.createHash('sha256').update(bytes).digest('hex');
  if(sha!==(k==='actor'?report.inputs['DI-0097@v02/actor_lod']:report.files[name]))throw Error('Different '+k);
  fs.writeFileSync(p.join(data,k+'.js'),'window.blobs.'+k+'="'+bytes.toString('base64')+'";\n');
}
const mm = geometry.detail.dimensions;
const cm=n=>(n/10).toFixed(1).replace('.',',');
const state={blobs:{},recipe:read('recipe.json'),parts:read('parts.json'),dims:cm(mm[2])+' см · гарда '+cm(mm[0])+' см'};
require(p.join(deps,'esbuild')).buildSync({entryPoints:[p.join(__dirname,'viewer.js')],nodePaths:[deps],
  bundle:true,format:'iife',minify:true,banner:{js:'Object.assign(window,'+JSON.stringify(state)+');'},
  outfile:p.join(out,'viewer.js')});
fs.copyFileSync(p.join(deps,'three/LICENSE'),p.join(out,'THREE-LICENSE.txt'));
fs.copyFileSync(p.join(__dirname,'index.html'),p.join(out,'index.html'));
