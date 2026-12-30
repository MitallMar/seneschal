const fs=require('node:fs'),path=require('node:path');
const esbuild=require(process.env.ESB||'esbuild');
const three=process.env.THREEDIR;
const [src,out]=process.argv.slice(2);
const buf=fs.readFileSync(src);
const raw={sha:require('node:crypto').createHash('sha256').update(buf).digest('hex'),data:buf.toString('base64')};
if(raw.sha!=='d1a65a1b197767504b830f4cc0488603bed120fce62ab184a88a33437b9c5ffa')throw Error('Use Trident04.glb');
const code=esbuild.buildSync({entryPoints:[path.join(__dirname,'stage.js')],alias:{three},bundle:true,
 write:false,format:'iife',minify:true,target:'es2020'}).outputFiles[0].text;
let page=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
const lic=fs.readFileSync(path.join(three,'LICENSE'),'utf8');
page=page.replace('<!--PROGRAM-->',()=>'<script>const RAW='+JSON.stringify(raw)+';\n'+code.replace(/<\/script/gi,'<\\/script')+'</script>\n<!--\n'+lic+'\n-->');
fs.writeFileSync(out,page,{flag:'wx'});
console.log(path.basename(out),fs.statSync(out).size,raw.sha.slice(0,12));
