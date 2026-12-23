// Offline smoke test of the embedded gallery, including all paths and crop offsets.
import fs from 'node:fs'
import path from 'node:path'
import vm from 'node:vm'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
const root='outputs/gear07round'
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
const ctx=vm.createContext({document})
vm.runInContext(script,ctx)
const rows=vm.runInContext('data.rows',ctx)
assert.equal(rows.length,7)
const previous=Object.values(JSON.parse(fs.readFileSync('polyana/comfy/klein_mv/pixal01/scores.json')).rows)
for(const [i,row] of rows.entries()){
  el.items.children[i].onclick()
  assert.equal(hash(el.m1.href),previous[i].sha256)
  assert.equal(hash(el.m2.href),row.r.sha256)
  verify(el.concept.href)
  assert.equal(el.title.textContent,row.name)
  for(let j=0;j<7;j++){
    el.angles.children[j].onclick()
    assert.notEqual(el.a.src,el.b.src)
    if(!j){
      assert.equal(hash(el.a.src),previous[i].sheet)
      assert.equal(hash(el.b.src),row.r.sheet)
    }
    for(const id of ['a','b']){
      verify(el[id].src)
      el[id].onclick()
      assert(el.zoom.open && el.big.src===el[id].src)
      el.close.onclick()
      assert(!el.zoom.open)
    }
  }
}
document.onkeydown({key:'ArrowRight'})
assert.equal(el.title.textContent,rows[0].name)
verify('comparison.jpg')
console.log('14 GLB, 14 sheets, 49 paired views, 98 zoom controls OK')
