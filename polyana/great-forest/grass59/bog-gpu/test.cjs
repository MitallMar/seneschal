const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert')
const html=fs.readFileSync('review.html','utf8')
const buttons=Array.from({length:4},()=>({setAttribute(k,v){this[k]=v}}))
const elements={}
function el(id){return elements[id]??={style:{},selectedIndex:0}}
const document={getElementById:el,querySelectorAll:s=>buttons}
vm.runInNewContext(fs.readFileSync('data.js','utf8')+html.split('<script>')[1].split('</script>')[0],{document})
const files=new Set()
for (const b of buttons) {
  b.onclick()
  assert.equal(b['aria-pressed'],'true')
  assert.equal(buttons.filter(x=>x['aria-pressed']=='true').length,1)
  for(let i=0;i<4;i++) {
    el('take').selectedIndex=i
    el('take').onchange()
    assert(!el('stats').textContent.includes('NaN'))
    for(const [id,link,part] of [['old','openA','_A_'],['new','openB','_FGTU15_']]){
      const f=el(id).src
      assert.equal(f,el(link).href)
      assert(f.includes(part) && fs.existsSync(f))
      files.add(f)
    }
  }
}
assert.equal(files.size,32)
for (const n of [0,20,50,100]){
  el('split').value=n
  el('split').oninput()
  assert.equal(el('rule').style.left,n+'%')
  assert.equal(el('new').style.clipPath,'inset(0 0 0 '+n+'%)')
}
assert(fs.statSync('Compare.mp4').size>1000000)
console.log(files.size,'links, 16 pairs, 4 divider positions, clip OK')
