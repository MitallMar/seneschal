// Single-file local review with the real mesh and its 4 exact conditioning images.
const fs=require('node:fs'),path=require('node:path');
const esbuild=require(process.env.ESB||'esbuild');
const [model,dir,output]=process.argv.slice(2);
const three=process.env.THREEDIR;
const f=fs.readFileSync(model);
const sha=require('node:crypto').createHash('sha256').update(f).digest('hex');
const b64=n=>fs.readFileSync(path.join(dir,n+'.png')).toString('base64');
const data={sha,model:f.toString('base64'),art:['01_front','02_nose_left','03_back','04_nose_right'].map(b64)};
const code=esbuild.buildSync({entryPoints:[path.join(__dirname,'review.js')],alias:{three},bundle:true,
 write:false,format:'iife',minify:true,target:'es2020'}).outputFiles[0].text;
let page=fs.readFileSync(path.join(__dirname,'review.html'),'utf8');
const lic=fs.readFileSync(path.join(three,'LICENSE'),'utf8');
page=page.replace('<!--PROGRAM-->',()=>'<script>const INPUT='+JSON.stringify(data)+';\n'+code.replace(/<\/script/gi,'<\\/script')+'</script>\n<!--\n'+lic+'\n-->');
fs.writeFileSync(output,page,{flag:'wx'});
console.log(path.basename(output),fs.statSync(output).size,sha.slice(0,12));
