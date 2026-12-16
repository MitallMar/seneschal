const fs=require("fs"),assert=require("assert");
const html=fs.readFileSync("review.html","utf8");
const fields={view:{value:"0"},order:{value:"direct"},a:{},b:{},grid:{},delta:{},left:{},right:{}};
const document={getElementById:k=>fields[k]};
eval(html.split("<script>")[1].split("</script>")[0]);
const files=new Set();
for(const order of ["direct","reverse","grass"]){
 for(const view of ["0","1"]){
  fields.order.value=order;
  fields.view.value=view;
  reset();
  const n=order==="grass"?(view==="0"?7:9):11;
  assert.equal(fields.grid.innerHTML.split("<tr ").length,n+1);
  for(let i=0;i<n;i++){
   fields.left.value=String(i);
   fields.right.value=String(n-1-i);
   show();
   assert(!/undefined|NaN/.test(JSON.stringify(fields)));
   for(const id of ["a","b"]){
    const path=fields[id].innerHTML.match(/src="([^"]+)"/)[1];
    assert(fs.statSync(path).size>100000);
    files.add(path);
   }
  }
 }
}
assert.equal(files.size,60);
console.log(files.size,"PNG");
