import {readFileSync,writeFileSync} from 'node:fs'
import {Script} from 'node:vm'
import {routes,goods,inputs,trial} from '../world.mjs'
const read=f=>readFileSync(new URL(f,import.meta.url),'utf8')
const chunks=['const modules={};','modules["../world.mjs"]={routes:'+JSON.stringify(routes)+',goods:'+JSON.stringify(goods)+',inputs:{capacity:'+JSON.stringify(inputs.capacity)+'},trial:'+trial.toString()+'};']
for(const name of ['common','knowledge','people','navigation','ground','contact','scale','trips','society','session','dara','view']){
  const file='./'+name+'.mjs',exports=[]
  const js=read(file).replace(/^import (\{[^}]+\}) from '([^']+)'/gm,(_,ids,path)=>{
    if(path!=='../world.mjs'&&!chunks.some(s=>s.startsWith('modules["'+path+'"]=')))throw Error('Missing import '+path)
    return 'const '+ids+'=modules["'+path+'"];'
  }).replace(/^export (const|class|function) (\w+)/gm,(_,type,id)=>{
    exports.push(id);return type+' '+id
  })
  chunks.push('modules["'+file+'"]=(()=>{\n'+js+'\n'+(name==='view'?read('browser-check.mjs'):'')+'\nreturn {'+exports.join(',')+'}})();')
}
const js='(()=>{"use strict";\n'+chunks.join('\n')+'\n})()'
new Script(js)
const html=read('index.html').replace('<script type="module" src="view.mjs"></script>',()=>'<script>'+js+'</script>')
writeFileSync(process.argv[2]||'society.html',html)
