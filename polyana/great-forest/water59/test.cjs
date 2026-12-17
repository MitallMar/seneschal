const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const page=fs.readFileSync('review.html','utf8');
const els={};
for(const [,id] of page.matchAll(/ id="(\w+)"/g))els[id]={value:2,style:{setProperty(){}}};
const buttons=Array.from(page.matchAll(/data-tag="(\w+)"/g),m=>({dataset:{tag:m[1]},setAttribute(){}}));
const document={getElementById:id=>els[id],querySelectorAll:()=>buttons};
vm.runInNewContext(page.match(/<script>([\s\S]*?)<\/script>/)[1],{document});
let count=0;
for(const btn of buttons){
    btn.onclick();
    const n=btn.dataset.tag==='Shape'?5:120;
    assert.equal(+els.frame.max,n-1);
    for(let i=0;i<n;i++){
        els.frame.value=i;
        els.frame.oninput();
        assert.equal(els.openTrial.href,btn.dataset.tag+'/Water.'+String(i).padStart(4,'0')+'.png');
        for(const href of [els.openBase.href,els.openTrial.href]) assert(fs.existsSync(href));
        count++;
    }
}
for(const [,link] of page.matchAll(/<video src="([^"]+)"/g))assert(fs.existsSync(link));
console.log(count,'pairs and both video links OK');
