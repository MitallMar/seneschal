import {source} from './lib.mjs'
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs'
import {resolve,join} from 'node:path'
import {createHash} from 'node:crypto'
const dir=resolve(process.argv[2]||'../out/stage2')
mkdirSync(dir,{recursive:true})
const read=path=>readFileSync(new URL(path,import.meta.url),'utf8').replaceAll('\r\n','\n')
const page=read('../index.html').replace('Карта капитана · Доля искателя','Карты и разведка · Доля искателя')
  .replace('/*style*/',()=>read('../chart.css')+'\n'+read('desk.css'))
  .replace('const fixture=/*fixture*/','')
  .replace('/*code*/',()=>[source,...['cartography','common','field-ui','trade-ui','years-ui','screen'].map(p=>read(p+'.js'))].join('\n'))
const out=join(dir,'Atlas2.html')
if(page.includes('/*code*/')||page.includes('/*style*/'))throw Error('missing template')
Function(page.split('<script>')[1].split('</script>')[0])
writeFileSync(out,page)
console.log(out,createHash('sha256').update(page).digest('hex'))
