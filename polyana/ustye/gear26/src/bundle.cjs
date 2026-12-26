const fs=require('node:fs'),path=require('node:path');
const art=process.argv[2]||'C:/Polyana/Dolya/art/Gear26';
const deps=process.argv[3]||'C:/Polyana/_work/Ustye/Gear26/view/node_modules';
const file=k=>path.join(art,k);
for(let f of ['index.html','workshop.css'])fs.copyFileSync(path.join(__dirname,f),file(f));
for(let [code,name] of [['full','team'],['low','team_lod']]){
 const a=fs.readFileSync(file('scene/'+name+'.glb'));
 fs.writeFileSync(file('scene/'+code+'.js'),"window.glb_"+code+"='"+a.toString('base64')+"';\n");
}
require(path.resolve(deps,'esbuild')).buildSync({entryPoints:[path.join(__dirname,'viewer.js')],outfile:file('viewer.js'),bundle:true,minify:true,nodePaths:[deps],legalComments:'inline',platform:'browser',format:'iife'});
fs.copyFileSync(path.resolve(deps,'three/LICENSE'),file('THREE-LICENSE.txt'));
