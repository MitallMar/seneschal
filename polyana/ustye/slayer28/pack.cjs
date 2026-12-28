const fs=require('fs'),path=require('path')
const root=process.argv[2]
const bundle=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'app.js')],nodePaths:[process.env.NODE_PATH],bundle:true,minify:true,write:false,target:'es2020'}).outputFiles[0].text
const read=n=>fs.readFileSync(path.join(__dirname,n),'utf8')
const chunks=[],table=new Map()
function load(n){
 const b=fs.readFileSync(path.join(root,n,'Sword.glb'))
 const size=b.readUInt32LE(12),doc=JSON.parse(b.subarray(20,20+size))
 const offsets=doc.images.map(i=>doc.bufferViews[i.bufferView]).flatMap(v=>[28+size+v.byteOffset,28+size+v.byteOffset+v.byteLength])
 const ends=[...new Set([0,...offsets,b.length])].sort((a,b)=>a-b)
 return ends.slice(1).map((end,i)=>{
 const text=b.subarray(ends[i],end).toString('base64')
 if(!table.has(text)){table.set(text,chunks.length);chunks.push(text)}
 return table.get(text)
 })
}
const assets=['B','S'].map(load)
fs.writeFileSync(path.join(root,'Slayer.html'),read('page.html').replace('REPORT',read('report.html')).replace('LICENSE',fs.readFileSync(path.join(process.env.NODE_PATH,'three','LICENSE'),'utf8')).replace('ASSETS',JSON.stringify({assets,chunks})).replace('BUNDLE',()=>bundle))
