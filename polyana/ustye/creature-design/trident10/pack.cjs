const fs=require('node:fs'),path=require('node:path');
const esbuild=require(process.env.ESB||'esbuild'),three=process.env.THREEDIR;
const [src,out]=process.argv.slice(2);
const book=JSON.parse(fs.readFileSync(path.join(src,'model.json'),'utf8'));
if(!['Trident10','Trident11'].includes(book.stem))throw Error('Incorrect version');
const buf=fs.readFileSync(path.join(src,book.stem+'.glb'));
const raw={sha:require('node:crypto').createHash('sha256').update(buf).digest('hex'),data:buf.toString('base64'),
           lengths:book.clips,target:book.target,hit:book.hit,beat:book.beat};
if(raw.sha!==book.sha)throw Error('Incorrect GLB');
const code=esbuild.buildSync({entryPoints:[path.join(__dirname,'stage.js')],alias:{three},bundle:true,
 write:false,format:'iife',minify:true,target:'es2020'}).outputFiles[0].text;
let page=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
if(book.stem==='Trident11'){
 page=page.replace('M4 &nbsp; / &nbsp; 10','M4 &nbsp; / &nbsp; 11')
     .replace('Трезубец · полёт</h1>','Трезубец · 10 взмахов/с</h1>');
}
const lic=fs.readFileSync(path.join(three,'LICENSE'),'utf8');
page=page.replace('<!--PROGRAM-->',()=>'<script>const RAW='+JSON.stringify(raw)+';\n'+code.replace(/<\/script/gi,'<\\/script')+'</script>\n<!--\n'+lic+'\n-->');
fs.writeFileSync(out,page,{flag:'wx'});
console.log(path.basename(out),fs.statSync(out).size,raw.sha.slice(0,12));
