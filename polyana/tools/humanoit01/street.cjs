// Specialised after CinderPlay. Merge the two skirt sections and five knit sections.
// Preserve positions, indices, tangents, bone weights, morphs, texture bytes and effective UVs.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const root=path.resolve(process.argv[2]),folder=path.join(root,'exports')
const input=fs.readFileSync(path.join(folder,'CinderPlay.glb'))
const size=input.readUInt32LE(12),src=JSON.parse(input.subarray(20,20+size)),bin=input.subarray(28+size)
const n={SCALAR:1,VEC2:2,VEC3:3,VEC4:4},types={5121:Uint8Array,5123:Uint16Array,5125:Uint32Array,5126:Float32Array}
const g=structuredClone(src),parts=[],seenViews=new Map(),seenAcc=new Map()
g.accessors=[];g.bufferViews=[]
let length=0
function bytes(i){
 const v=src.bufferViews[i]
 assert.equal(v.buffer,0)
 return bin.subarray(v.byteOffset||0,(v.byteOffset||0)+v.byteLength)
}
function push(b,props){
 const view={...props,byteOffset:length,byteLength:b.byteLength,buffer:0}
 parts.push(Buffer.from(b.buffer,b.byteOffset,b.byteLength))
 length+=b.byteLength
 if(length%4){parts.push(Buffer.alloc(4-length%4));length+=4-length%4}
 return g.bufferViews.push(view)-1
}
function copyView(i){
 if(!seenViews.has(i))seenViews.set(i,push(bytes(i),src.bufferViews[i]))
 return seenViews.get(i)
}
function copyAcc(i){
 if(!seenAcc.has(i)){
   const a=structuredClone(src.accessors[i])
   if(a.bufferView!=null)a.bufferView=copyView(a.bufferView)
   if(a.sparse)for(const e of [a.sparse.indices,a.sparse.values])e.bufferView=copyView(e.bufferView)
   seenAcc.set(i,g.accessors.push(a)-1)
 }
 return seenAcc.get(i)
}
function read(i){
 const a=src.accessors[i],b=bytes(a.bufferView)
 assert(!a.sparse && !a.byteOffset && !src.bufferViews[a.bufferView].byteStride)
 const v=new (types[a.componentType])(b.buffer,b.byteOffset,b.byteLength/types[a.componentType].BYTES_PER_ELEMENT)
 assert.equal(v.length,n[a.type]*a.count)
 return v
}
function pack(data,type,componentType,target,ranges=false){
 const a={bufferView:push(data,{target}),componentType,type,count:data.length/n[type]}
 if(ranges){
   a.min=Array(n[type]).fill(Infinity);a.max=Array(n[type]).fill(-Infinity)
   data.forEach((v,i)=>{const j=i%n[type];a.min[j]=Math.min(a.min[j],v);a.max[j]=Math.max(a.max[j],v)})
 }
 return g.accessors.push(a)-1
}
const ps=src.meshes[0].primitives
assert.equal(ps.length,14)
assert.equal(src.meshes.length,1)
for(const [i,p] of ps.entries())assert.equal(i,p.material)
const keep=[0,1,2,3,4,5,6,7,8,9,10,11,14,15]
g.images=keep.map(i=>({...src.images[i],bufferView:copyView(src.images[i].bufferView)}))
g.textures=keep.map((i,j)=>{
 const s=src.textures[i]
 assert.equal(s.source,i);assert.equal(s.sampler,i)
 return {...s,source:j,sampler:j}
})
g.samplers=keep.map(i=>src.samplers[i])
g.materials=g.materials.slice(0,7)
function copyAttrs(attrs){
 return Object.fromEntries(Object.entries(attrs).map(([k,i])=>[k,copyAcc(i)]))
}
const dst=ps.slice(0,7).map(p=>({...p,indices:copyAcc(p.indices),attributes:copyAttrs(p.attributes),targets:p.targets.map(copyAttrs)}))
const details=[]
function merge(ids,name){
 const orig=src.materials[ids[0]],base=structuredClone(orig)
 const bc=m=>m.pbrMetallicRoughness.baseColorTexture
 const tint=m=>m.pbrMetallicRoughness.baseColorFactor
 const scale=t=>t.extensions.KHR_texture_transform.scale
 const tex=m=>[bc(m),m.normalTexture]
 const keys=Object.keys(ps[ids[0]].attributes)
 const idx=[],chunks=Object.fromEntries(keys.map(k=>[k,[]]))
 let count=0
 for(const i of ids){
    const p=ps[i],m=src.materials[i]
    assert.deepEqual(Object.keys(p.attributes).sort(),[...keys].sort())
    const test=structuredClone(m)
    for(const [j,t] of tex(test).entries()){
       const origin=tex(orig)[j]
       assert.ok(bytes(src.images[t.index].bufferView).equals(bytes(src.images[origin.index].bufferView)))
       assert.deepEqual(src.samplers[t.index],src.samplers[origin.index])
       assert.deepEqual(scale(t),scale(bc(m)))
       t.index=origin.index
       t.extensions.KHR_texture_transform.scale=scale(origin)
    }
    test.name=orig.name
    test.pbrMetallicRoughness.baseColorFactor=tint(orig)
    assert.deepEqual(test,orig)
    assert.equal(p.targets.length,51)
    assert.ok(p.targets.every(t=>Object.keys(t).length===1&&t.POSITION===p.targets[0].POSITION))
    assert.ok(read(p.targets[0].POSITION).every(x=>x===0))
    const offset=count
    for(const v of read(p.indices))idx.push(v+offset)
    count+=src.accessors[p.attributes.POSITION].count
    for(const k of keys){
       let values=read(p.attributes[k])
       const origAcc=src.accessors[ps[ids[0]].attributes[k]],a=src.accessors[p.attributes[k]]
       assert.equal(a.type,origAcc.type);assert.equal(a.componentType,origAcc.componentType)
       if(k==='TEXCOORD_0'){
         const rate=scale(bc(m)).map((x,j)=>x/scale(bc(orig))[j])
         values=values.map((v,j)=>v*rate[j%2])
       }
       if(k==='COLOR_0'){
         assert.ok(values.every(x=>x===255))
         const ratio=tint(m).map((v,j)=>v/tint(orig)[j])
         assert.ok(ratio.every(v=>v>=0&&v<=1))
         values=Float32Array.from(values,(_,j)=>ratio[j%4])
       }else assert(!a.normalized)
       chunks[k].push(values)
    }
    details.push({from:i,to:name,start:offset,count:count-offset,faces:src.accessors[p.indices].count/3})
 }
 base.name=name
 for(const t of tex(base)){
   t.index=keep.indexOf(t.index)
   assert.ok(t.index>=0)
 }
 const material=g.materials.push(base)-1,attributes={}
 for(const k of keys){
   const a=src.accessors[ps[ids[0]].attributes[k]]
   const type=k==='COLOR_0'?5126:a.componentType
   const values=new (types[type])(count*n[a.type])
   let offset=0
   for(const chunk of chunks[k]){values.set(chunk,offset);offset+=chunk.length}
   assert.equal(offset,values.length)
   attributes[k]=pack(values,a.type,type,34962,k==='POSITION')
 }
 const zero=pack(new Float32Array(count*3),'VEC3',5126,34962,true)
 const indices=pack(new Uint32Array(idx),'SCALAR',5125,34963)
 dst.push({attributes,indices,material,targets:Array.from({length:51},()=>({POSITION:zero}))})
}
merge([7,8],'Pleats')
merge([9,10,11,12,13],'Knit')
g.meshes[0].primitives=dst
g.meshes[0].name='CinderStreet'
g.nodes.find(n=>n.mesh===0).name='CinderStreet'
for(const skin of g.skins)skin.inverseBindMatrices=copyAcc(skin.inverseBindMatrices)
const triangles=dst.reduce((sum,p)=>sum+g.accessors[p.indices].count/3,0)
assert.equal(triangles,41221)
g.buffers=[{byteLength:length}]
g.asset.generator+=' + shared cloth sections'
const raw=Buffer.from(JSON.stringify(g)),json=Buffer.alloc(Math.ceil(raw.length/4)*4,32)
raw.copy(json)
const header=Buffer.alloc(20),chunk=Buffer.alloc(8)
header.write('glTF');header.writeUInt32LE(2,4);header.writeUInt32LE(28+json.length+length,8)
header.writeUInt32LE(json.length,12);header.write('JSON',16)
chunk.writeUInt32LE(length);chunk.write('BIN\0',4)
const file=Buffer.concat([header,json,chunk,...parts])
assert.equal(file.length,header.readUInt32LE(8))
fs.writeFileSync(path.join(folder,'CinderStreet.glb'),file,{flag:'wx'})
fs.writeFileSync(path.join(root,'logs','CinderStreet-map.json'),JSON.stringify(details,null,2))
console.log(file.length,triangles,dst.length,g.materials.length,g.images.length)
