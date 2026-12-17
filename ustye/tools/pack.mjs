// Standalone offline build. No paths or external libraries are fetched by the browser.
import {build} from 'esbuild'
import {readFileSync as read, writeFileSync as write, existsSync, mkdirSync} from 'node:fs'
import {join, resolve} from 'node:path'
import {fileURLToPath} from 'node:url'
import {execFileSync} from 'node:child_process'
const root=fileURLToPath(new URL('../',import.meta.url))
const input=name=>read(join(root,name),'utf8')
const [dest,output='Устье-03.html',format='webp']=process.argv.slice(2)
if(!dest||!/^[^\\/]+\.html$/i.test(output))throw Error('node tools/pack.mjs <directory> [filename.html] [webp|png|plain]')
if(!['webp','png','plain'].includes(format))throw Error('Use webp, png or plain')
const out=resolve(dest)
const art={}
const sources=['04-stan','stan-built','05-lica','faces-b','faces-c','threshold','depths','business','goods','01-dvor','02-dvor','03-gorod','frost','frost-built','keys','upper','lower','rights','faces-d','signals','autumn','kin-a','kin-b','houses']
mkdirSync(out,{recursive:true})
const bundle=await build({entryPoints:[join(root,'ui/app.ts')],platform:'browser',format:'iife',target:'es2022',
  bundle:true,charset:'utf8',write:false,legalComments:'none',minify:false})
for(const stem of format==='plain'?[]:sources){
  const file=join(out,'art',stem+'.png')
  if(!existsSync(file))throw Error('Missing artwork: '+stem+'.png')
  // Only a transport transcode. Source pixels retain their original framing and dimensions.
  const data=format==='webp'?execFileSync('ffmpeg',['-hide_banner','-loglevel','error','-i',file,
    '-vcodec','libwebp','-quality','90','-compression_level','3','-frames:v','1','-f','image2pipe','pipe:1'],
    {maxBuffer:12*1024*1024,windowsHide:true}):read(file)
  if(data.length<5000)throw Error('Bad image data '+stem)
  art[stem]=data.toString('base64')
}
const js=bundle.outputFiles[0].text
const css=['theme','screens','small','school'].map(n=>input('ui/'+n+'.css')).join('\n')
const html=input('ui/index.html')
  .replace('<style></style>',()=>'<style>'+css+'</style>')
  .replace('/*ASSETS*/',()=>'window.USTYE={codec:"'+format+'",art:'+JSON.stringify(art)+'}')
  .replace('/*APP*/',()=>js.replace(/<\/script/gi,'<\\/script'))
if(!html.includes('window.USTYE=')||html.includes('/*APP*/'))throw Error('Build tokens missing')
const target=join(out,output)
write(target,html,'utf8')
console.log('Готово',target,'·',Object.keys(art).length,'иллюстраций ·',Buffer.byteLength(html),'байт')
