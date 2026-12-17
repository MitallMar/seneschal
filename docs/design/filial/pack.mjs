// Собирает локальный выпуск с эскизами в один файл. Сами изображения в Git не входят.
import {readFileSync as read, writeFileSync as write} from 'node:fs'
import {join,resolve} from 'node:path'
import {fileURLToPath} from 'node:url'
const here=fileURLToPath(new URL('.',import.meta.url))
const args=process.argv.slice(2)
if(!args.length)throw Error('node pack.mjs <каталог с пятью эскизами> [имя результата.html]')
const folder=resolve(args[0])
const file=join(folder,args[1]||'Устье.html')
if(!file.endsWith('.html'))throw Error('Нужно имя .html')
const images=['01-dvor','02-dvor','03-gorod','04-stan','05-lica'].map(name=>{
  const data=read(join(folder,name+'.png'))
  if(data.toString('hex',0,8)!=='89504e470d0a1a0a')throw Error('Нужен PNG '+name)
  return 'data:image/png;base64,'+data.toString('base64')
})
let src=read(join(here,'proba.html'),'utf8').replace('const art = null',()=> 'const art = '+JSON.stringify(images))
for(const name of ['model.js','view.js']){
 const js=read(join(here,name),'utf8')
 if(js.includes('</script>'))throw Error(name)
 src=src.replace('<script src="'+name+'"></script>',()=>'<script>\n'+js+'\n</script>')
}
if(src.includes('<script src=')||!src.includes('const art = ['))throw Error('Проверьте шаблон')
write(file,src,'utf8')
console.log('Готово',file,Buffer.byteLength(src),'байт')
