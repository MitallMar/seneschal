const fs=require('fs'),path=require('path'),sharp=require('sharp')
const root=process.argv[2],node=process.env.NODE_PATH
const file=name=>path.join(__dirname,name)
const read=name=>fs.readFileSync(file(name),'utf8')
function pad(b,fill=0){return Buffer.concat([b,Buffer.alloc((4-b.length%4)%4,fill)])}
function uint(n){let a=Buffer.alloc(4);a.writeUInt32LE(n);return a}
async function reduce(path){
 const b=fs.readFileSync(path),size=b.readUInt32LE(12),doc=JSON.parse(b.subarray(20,20+size))
 const views=[]
 let offset=0
 for(let [i,v] of doc.bufferViews.entries()){
  let start=28+size+(v.byteOffset||0),data=b.subarray(start,start+v.byteLength)
  let img=doc.images.find(q=>q.bufferView===i)
  if(img){
    data=await sharp(data).resize({width:img.name.includes('Rough')?640:1280,withoutEnlargement:true}).jpeg({quality:89,chromaSubsampling:'4:4:4'}).toBuffer()
    img.mimeType='image/jpeg'
  }
  v.byteOffset=offset;v.byteLength=data.length
  data=pad(data);views.push(data);offset+=data.length
 }
 doc.buffers[0].byteLength=offset
 const json=pad(Buffer.from(JSON.stringify(doc)),32)
 return Buffer.concat([Buffer.from('glTF'),uint(2),uint(28+offset+json.length),uint(json.length),Buffer.from('JSON'),json,uint(offset),Buffer.from('BIN\0'),...views])
}
function bundle(name){
 return require('esbuild').buildSync({entryPoints:[file(name+'.js')],nodePaths:[node],bundle:true,minify:true,write:false,target:'es2020'}).outputFiles[0].text.replaceAll('</script','<\\/script')
}
async function build(){
 let glb=await reduce(path.join(root,'Kit','Blocks.glb'))
 const template=read('rack.html')
 const license=fs.readFileSync(path.join(node,'three','LICENSE'),'utf8')
 const html=template.replace('PACK',JSON.stringify(glb.toString('base64'))).replace('BUNDLE',()=>bundle('rack')).replace('LICENSES',license)
 fs.writeFileSync(path.join(root,'Kit','Quarry.html'),html)
}
if(require.main===module)build()
module.exports={bundle,reduce}
