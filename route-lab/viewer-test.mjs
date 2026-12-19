// Exercise the offline file without an external server or browser dependency.
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import assert from 'node:assert/strict';
const html=readFileSync(process.argv[2],'utf8');
const parts=html.split('<script>');assert.equal(parts.length,2);
const controls=new Map();
const el=id=>{
  if(!controls.has(id))controls.set(id,{selectedIndex:0,value:0,style:{}});
  return controls.get(id);
};
let frame;
const sandbox={document:{getElementById:el,querySelectorAll:()=>[]},
  performance:{now:()=>1},requestAnimationFrame:c=>{frame=c}};
runInNewContext(parts[1].split('</script>')[0],sandbox,{timeout:1000});
assert.equal(el('finish').textContent,'81,1 с');
el('target').selectedIndex=1;el('target').onchange();
assert.equal(el('finish').textContent,'119,7 с');
el('play').onclick();el('speed').value=3;frame(18001);
assert.match(el('state').textContent,/очереди/);
let tests=0;
for(let i=0;i<3;i++)for(let j=0;j<5;j++)for(let k=0;k<2;k++){
  el('scene').selectedIndex=i;el('load').selectedIndex=j;el('target').selectedIndex=k;
  el('load').onchange();
  for(let n=0;n<2;n++){
    el('reverse').onclick();
    assert.equal(el('play').disabled,i===1&&(j===1||j===2));
    if(!el('play').disabled){
      el('seek').value=1000;el('seek').oninput();
      assert.equal(el('state').textContent,'Весь отряд у цели');
    }
    assert.ok(!/NaN|undefined/.test(el('map').innerHTML));
    tests++;
  }
}
console.log(tests,'viewer states OK');
