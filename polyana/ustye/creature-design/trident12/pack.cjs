const fs=require('node:fs'),path=require('node:path');
const esbuild=require(process.env.ESB||'esbuild'),three=process.env.THREEDIR;
const [src,out]=process.argv.slice(2);
const buf=fs.readFileSync(src);
const raw={sha:require('node:crypto').createHash('sha256').update(buf).digest('hex'),data:buf.toString('base64')};
if(raw.sha!=='e585368a65d9f81987ed7171fc3cc5d52234de8605724a484eba357b602b4b01')throw Error('Use Trident11');
const code=esbuild.buildSync({entryPoints:[path.join(__dirname,'stage.js')],alias:{three},bundle:true,
 write:false,format:'iife',minify:true,target:'es2020'}).outputFiles[0].text;
let page=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
const lic=fs.readFileSync(path.join(three,'LICENSE'),'utf8');
page=page.replace('<!--PROGRAM-->',()=>'<script>const RAW='+JSON.stringify(raw)+';\n'+code.replace(/<\/script/gi,'<\\/script')+'</script>\n<!--\n'+lic+'\n-->');
fs.writeFileSync(out,page,{flag:'wx'});
console.log(path.basename(out),fs.statSync(out).size,raw.sha.slice(0,12));
