// Run from the repository root without a web server.
import fs from 'node:fs'
import path from 'node:path'
import vm from 'node:vm'
import assert from 'node:assert/strict'
const root='outputs/gear07d3'
const html=fs.readFileSync(root+'/review.html','utf8')
const ids=new Map()
function element(){return {style:{},children:[],append(x){this.children.push(x)},setAttribute(k,v){this[k]=v}}}
for(const match of html.matchAll(/ id="(\w+)"/g))ids.set(match[1],element())
const $=id=>ids.get(id)
const window={}
vm.runInNewContext(html.match(/<script>([\s\S]+?)<\/script>/)[1],{document:{getElementById:$,createElement:element},window})
assert.equal($('items').children.length,7)
assert.equal($('views').children.length,5)
const files=new Set()
for (const item of $('items').children){
  item.onclick()
  assert.ok($('note').textContent.length)
  for(const view of $('views').children){
    view.onclick()
    for(const id of ['a','b','art','orig','new','pair']){
      const f=path.join(root,$(id).src||$(id).href)
      assert.ok(fs.statSync(f).size>0)
      files.add(f)
    }
    $('zoom').oninput({target:{value:3}})
    assert.equal($('a').style.transform,$('b').style.transform)
  }
}
assert.equal(files.size,98)
window.onkeydown({target:{tagName:'BODY'},key:'ArrowRight',preventDefault(){}})
assert.ok($('a').src.startsWith('case1/'))
console.log('7 cases, 35 view pairs, 98 paths OK')
