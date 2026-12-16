const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert')
const html=fs.readFileSync('review.html','utf8')
function make(){return {style:{setProperty:(k,v)=>{}},setAttribute:()=>{},replaceChildren(...args){this.options=args}}}
const els={},nav={'#mode button':[make(),make()],'#views button':[make(),make(),make()]}
const document={querySelector:s=>els[s]??=make(),querySelectorAll:s=>nav[s]}
const ctx={document,Option:function(text,value){return {text,value}}}
const src=fs.readFileSync('data.js','utf8')+html.split('<script>')[1].split('</script>')[0]
vm.runInNewContext(src,ctx)
let n=0
for (const mode of nav['#mode button']){
 mode.onclick()
 for(const view of nav['#views button']){
  view.onclick()
  for(const a of els['#a'].options)for(const b of els['#b'].options){
   els['#a'].value=a.value;els['#b'].value=b.value;els['#b'].onchange()
   for(const name of ['#left','#right'])assert(fs.statSync(els[name].src).size>500000)
   n++
  }
 }
}
console.log(n,'comparisons')
