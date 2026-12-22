// Offline smoke test of the embedded gallery, including all paths and crop offsets.
import fs from 'node:fs'
import path from 'node:path'
import vm from 'node:vm'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
const root='outputs/gear07pixal'
const html=fs.readFileSync(root+'/review.html','utf8')
const script=html.split('<script>')[1].split('</script>')[0]
const file=p=>path.join(root,p)
const hash=p=>createHash('sha256').update(fs.readFileSync(file(p))).digest('hex')
const verify=p=>assert.ok(fs.statSync(file(p)).size>500,p)
class Element {
  children=[]
  open=false
  lastChild={}
  replaceChildren(...v){this.children=v}
  add(v){this.children.push(v);this.value??=v.value}
  showModal(){this.open=true}
  close(){this.open=false}
  scrollTo(){}
  dataset={}
  getContext(){return {drawImage:(img,...rect)=>{this.rect=rect;this.url=img.src}}}
  toDataURL(){return this.url+':'+this.rect}
}
const el=Object.fromEntries([...html.matchAll(/ id="(\w+)"/g)].map(m=>[m[1],new Element()]))
const document={getElementById:id=>el[id],createElement:()=>new Element()}
class Image {
  set src(v){this.url=v;verify(v);this.onload()}
  get src(){return this.url}
}
class Option {constructor(text,value){this.value=value}}
const ctx=vm.createContext({document,Image,Option})
vm.runInContext(script,ctx)
const rows=vm.runInContext('data.items',ctx)
assert.equal(rows.length,7)
assert.equal(el.other.children.length,4)
for(const [i,row] of rows.entries()){
  el.nav.children[i].onclick()
  assert.equal(hash(el.model.href),row.score.sha256)
  assert.equal(hash(el.full.href),row.score.sheet)
  verify(el.source.href)
  assert.equal(el.title.textContent,row.name)
  for(const opt of el.other.children){
    el.other.value=opt.value
    el.other.onchange()
    for(let j=0;j<=4;j++){
      el.angles.children[j].onclick()
      for(const [id,key] of [['a','pixal'],['b',opt.value]]){
        const p=row.paths[key]
        verify(p)
        const crop=[(j-1)%2*1024,Math.floor((j-1)/2)*1024,1024,1024,0,0,1024,1024]
        assert.equal(el[id].url,p);assert.deepEqual(el[id].rect,j?crop:[0,0,2048,2048,0,0,2048,2048])
        el[id].onclick()
        assert(el.zoom.open && el.large.url===p && String(el.large.rect)===String(el[id].rect))
        el.close.onclick()
        assert(!el.zoom.open)
      }
    }
  }
}
document.onkeydown({target:{},key:'ArrowRight'})
assert.equal(el.title.textContent,rows[0].name)
verify('comparison.jpg')
console.log('Verified 7 GLBs, 7 sources, 35 sheets, 140 comparison states and both zoom controls.')
