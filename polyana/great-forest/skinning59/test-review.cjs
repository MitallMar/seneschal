const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert")
const {fileURLToPath}=require("node:url")
const html=fs.readFileSync("review.html","utf8")
const elements={},figures=[{},{}].map(()=>{let kids={};return {querySelector:s=>kids[s]??={}}})
const document={querySelector:s=>elements[s]??={selectedIndex:0,replaceChildren(...args){this.options=args;this.value=args[0].value}},querySelectorAll:s=>figures}
const ctx={document,Option:function(text,value){return {text,value}}}
vm.runInNewContext(html.split("<script>")[1].split("</script>")[0],ctx)
let n=0
for(let m=0;m<5;m++){
 const scene=elements["#scene"],frame=elements["#frame"],left=elements["#left"]
 scene.selectedIndex=m;scene.onchange()
 for(const {value} of left.options){
  left.value=value
  for(let i=0;i<=frame.max;i++){
   frame.value=i;frame.oninput()
   const url=figures[0].querySelector("img").src
   assert.equal(figures[0].querySelector("a").href,url)
   const f=url.startsWith("file:")?fileURLToPath(url):url; const fd=fs.openSync(f,"r"); const buf=Buffer.alloc(24); fs.readSync(fd,buf,0,24,0);fs.closeSync(fd);assert(buf.toString("hex",0,8)==="89504e470d0a1a0a" && buf.readUInt32BE(16)===(m?2046:960) && buf.readUInt32BE(20)===(m?1280:540),url)
   n++
  }
 }
}
console.log("Checked",n,"frames")
