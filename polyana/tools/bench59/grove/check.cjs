const fs=require("fs"),assert=require("assert");
const html=fs.readFileSync("grove.html","utf8");
const ctx=new Proxy({createImageData:(x,y)=>({data:new Uint8Array(x*y*4)}),measureText:()=>({width:15})},{get:(target,k)=>target[k]||(()=>{})});
const ids={};
for(const id of ["map","zoom","alt","algo","seed","stats","hover","times","label","caption","hit","counts"]){
 ids[id]={width:1000,height:800,getContext:()=>ctx,selectedOptions:[{text:"ok"}],value:id==="seed"?"11":"ex"};
}
const buttons=["original","plan","clear","grove"].map(m=>({dataset:{m},classList:{toggle(){}}}));
const document={getElementById:id=>ids[id],createElement:()=>ids.map,querySelectorAll:()=>buttons};
eval(html.split("<script>")[1].split("</script>")[0]);
assert(ids.stats.innerHTML.includes("158"));
let n=0;
for(const b of buttons.slice(1))for(const seed of ["11","12","13"])for(const algo of ["native","ex","square","circle"]){
  ids.seed.value=seed;ids.algo.value=algo;b.onclick();
  for(const name of ["counts","times","stats"])assert(!/NaN|undefined/.test(ids[name].innerHTML));
  if(seed=="11"&&algo=="ex"&&b.dataset.m=="clear")assert(ids.stats.innerHTML.includes("144"));
  n++;
}
console.log(n,"layouts OK");
