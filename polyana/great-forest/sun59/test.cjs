const assert=require("node:assert"),fs=require("node:fs"),vm=require("node:vm");
const html=fs.readFileSync("review.html","utf8");
const ctx=new Proxy({}, {get:(t,k)=>t[k]??(()=>{})});
const elements={},buttons=Array.from({length:4},()=>({setAttribute(k,v){this[k]=v}}))
function el(id){
 return elements[id]??={selectedIndex:0,style:{},options:[],add(o){this.options.push(o);this.value??=o.value},getContext(){return ctx},getBoundingClientRect(){return {width:420,height:420,left:0,top:0}}}
}
const document={getElementById:el,querySelectorAll:()=>buttons}
const box={document,Option:function(label,value){this.value=value;this.label=label}}
vm.runInNewContext(fs.readFileSync("data.js","utf8")+html.split("<script>")[1].split("</script>")[0],box)
const links=new Set()
for(const test of el("trial").options){
 el("trial").value=test.value;el("trial").onchange()
 const n=Number(el("count").textContent.split(" из")[0].replace(/\D/g,''))
 assert.strictEqual(n,({Near:171,Wide:427,Views:986,MovieArc:510,NoRing:0})[test.value]??1226)
 for(const b of buttons){
  b.onclick()
  assert.equal(b["aria-pressed"],"true")
  assert.equal(buttons.filter(x=>x["aria-pressed"]==="true").length,1)
  for(const s of [0,1,2]){
    el("moment").selectedIndex=s;el("moment").onchange()
    for(const [id,link] of [["base","openA"],["comp","openB"]]){
      const file=el(id).src;assert(fs.existsSync(file)&&file==el(link).href)
      assert(file.startsWith((id=="base"?"Again":test.value)+"/"));links.add(file)
    }
    assert(!el("stats").innerHTML.includes("NaN"))
  }
 }
}
for(const v of [0,25,50,100]){
 el("split").value=v;el("split").oninput();assert(el("comp").style.clipPath.includes(v+"%"))
 el("map").onclick({clientX:v*4,clientY:v*3})
 assert(!el("pick").textContent.includes("NaN"))
}
assert.equal(links.size,12*el('trial').options.length)
console.log(links.size,"shots, controls and counts OK")
