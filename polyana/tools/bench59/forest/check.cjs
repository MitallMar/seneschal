const fs=require("fs"),assert=require("assert");
const html=fs.readFileSync("review.html","utf8");
const el={run:{value:"detail"},nav:{},article:{},note:{}};
const document={getElementById:k=>el[k],querySelector:k=>el[k]};
eval(html.split("<script>")[1].split("</script>")[0]);
for(const mode of ["detail","repeat"]){
 el.run.value=mode;
 for(let j=0;j<3;j++){
  draw(j);
  const a=el.article.innerHTML;
  assert(!a.includes("NaN")&&!a.includes("undefined"));
  const files=[...a.matchAll(/<img src="([^"]+)"/g)];
  assert.equal(files.length,3);
  files.forEach(m=>assert(fs.statSync(m[1]).size>100000));
  console.log(mode,j,el.note.textContent);
 }
}
