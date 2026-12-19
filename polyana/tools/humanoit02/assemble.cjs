// Pack one Humanoit game export with modular town clothes, keeping its 52 bones and facial morphs.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const root=path.resolve(process.argv[2]),id=process.argv[3],outDir=process.argv[4]||'finished'
assert.ok(require('./residents.json').some(r=>r.id===id))
assert.ok(/^[A-Za-z0-9_-]+$/.test(outDir))
const base=path.resolve(root,'..','Humanoit01')
const opt=require('node:module').createRequire(path.join(base,'src','package.json'))('meshoptimizer').MeshoptSimplifier
const input=fs.readFileSync(path.join(root,'exports',id+'.glb'))
const jlen=input.readUInt32LE(12),src=JSON.parse(input.subarray(20,20+jlen)),bin=input.subarray(28+jlen)
const g=structuredClone(src),parts=[]
g.accessors=[];g.bufferViews=[]
assert.equal(src.buffers.length,1);assert(!src.animations?.length)
assert.equal(src.skins[0].joints.length,52)
const fields={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT4:16}
const typ={5121:Uint8Array,5123:Uint16Array,5125:Uint32Array,5126:Float32Array}
let size=0
function add(bytes,target){
 let v={buffer:0,byteOffset:size,byteLength:bytes.byteLength}
 if(target)v.target=target
 parts.push(Buffer.from(bytes.buffer,bytes.byteOffset,bytes.byteLength))
 size+=v.byteLength
 if(size%4){parts.push(Buffer.alloc(4-size%4));size+=4-size%4}
 return g.bufferViews.push(v)-1
}
function array(ref,T,n,d){
 let v=src.bufferViews[ref.bufferView]
 if(v.byteStride)assert.equal(v.byteStride,T.BYTES_PER_ELEMENT*d)
 const offset=(v.byteOffset||0)+(ref.byteOffset||0)
 assert(offset+n*d*T.BYTES_PER_ELEMENT<=bin.byteLength)
 return new T(bin.buffer,bin.byteOffset+offset,n*d)
}
function decode(i){
 const a=src.accessors[i],k=fields[a.type],T=typ[a.componentType]
 let t=a.bufferView==null?new T(a.count*k):array(a,T,a.count,k)
 if(a.sparse){
    t=t.slice()
    const {indices,values,count}=a.sparse
    const ix=array(indices,typ[indices.componentType],count,1),val=array(values,T,count,k)
    for(let i=0;i<count;i++)for(let j=0;j<k;j++)t[ix[i]*k+j]=val[i*k+j]
 }
 return t
}
function pack(a,data,target,morph=false){
 const k=fields[a.type],n=data.length/k
 assert(n>0&&Number.isInteger(n))
 let b={componentType:a.componentType,count:n,type:a.type}
 if(a.normalized)b.normalized=true
 if(a.min||a.max){
    b.min=Array(k).fill(Infinity);b.max=Array(k).fill(-Infinity)
    for(let i=0;i<n;i++)for(let j=0;j<k;j++){
        const x=data[k*i+j]
        b.min[j]=Math.min(b.min[j],x);b.max[j]=Math.max(b.max[j],x)
    }
 }
 if(morph){
    const ix=[],vals=[]
    outer:for(let i=0;i<n;i++)for(let j=0;j<k;j++)if(data[i*k+j]!==0){
        ix.push(i);for(let z=0;z<k;z++)vals.push(data[i*k+z]);continue outer
    }
    // Interchange skips an entire primitive if a morph has no backing buffer.
    if(ix.length===0){b.bufferView=add(data,target);return g.accessors.push(b)-1}
    if(ix.length<n*.7){
        const type=n<=65535?5123:5125
        b.sparse={count:ix.length,indices:{bufferView:add(new typ[type](ix)),componentType:type},
             values:{bufferView:add(new data.constructor(vals))}}
        return g.accessors.push(b)-1
    }
 }
 b.bufferView=add(data,target)
 return g.accessors.push(b)-1
}
const THREE=require('node:module').createRequire(path.join(base,'src','package.json'))('three')
const stages={ 'Baked hair cards':6300, 'Fitted body':11400, 'Right eye':380, 'Left eye':380,
  'Individual brow hairs':1960,'Articulated lashes':1250,'Teeth':1530 }
const nodeFor=i=>src.nodes.find(v=>v.mesh===i)
const first=src.nodes.find(v=>v.name==='Fitted body').mesh
const clothStart=first+6
assert.deepEqual(src.meshes.slice(0,clothStart).map((_,i)=>nodeFor(i).name),Object.keys(stages).slice(first?0:1))
assert.ok(first===0||first===1)
const cloth=fs.readFileSync(path.join(root,outDir,id+'.town'))
const meta=JSON.parse(fs.readFileSync(path.join(root,outDir,id+'.json')))
assert.equal(meta.id,id)
const s0=g.skins[0],ib=decode(s0.inverseBindMatrices)
const joint=name=>s0.joints.findIndex(i=>g.nodes[i].name==='mixamorig'+name)
function bind(name){const j=joint(name);assert(j>=0);return new THREE.Vector3().setFromMatrixPosition(new THREE.Matrix4().fromArray(ib,j*16).invert())}
const neck=bind('Neck')
function filterSkin(ids,pos){
  const keep=new Uint8Array(pos.length/3)
  for(let i=0;i<keep.length;i++){
    const v=new THREE.Vector3().fromArray(pos,3*i)
    if(v.y>neck.y-.016&&Math.abs(v.x)<(v.y<neck.y+.028?.068:.17))keep[i]=1
    else if(Math.abs(v.x)>.23){
       const side=v.x>0?'Left':'Right'
       const wrist=bind(side+'Hand'),dir=wrist.clone().sub(bind(side+'ForeArm')).normalize()
       if(v.sub(wrist).dot(dir)>-.032)keep[i]=1
    }
  }
  const out=[]
  for(let i=0;i<ids.length;i+=3)if(keep[ids[i]]&&keep[ids[i+1]]&&keep[ids[i+2]])out.push(ids[i],ids[i+1],ids[i+2])
  return Uint32Array.from(out)
}
async function reduce(){
 await opt.ready
 let log=[],oldFaces=0,newFaces=0,maps={}
 g.meshes=g.meshes.slice(0,clothStart)
 for(let idx=0;idx<g.meshes.length;idx++){
   const name=src.nodes.find(v=>v.mesh===idx).name, mesh=g.meshes[idx], ps=mesh.primitives
   assert.equal(ps.length,1)
   const ref=ps[0].attributes
   assert(ps.every(p=>p.attributes.POSITION===ref.POSITION))
   const pos=decode(ref.POSITION),norm=decode(ref.NORMAL),uv=decode(ref.TEXCOORD_0)
   if(name==='Baked hair cards'){
      // Tailor loose ends to the cape and hat. Keep short scalp strands at their roots.
      const k=Number(id.slice(1,3)),[_,ey,ez]=meta.eye
      const ease=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)}
      for(let j=0;j<pos.length;j+=3){
         const x=pos[j],y=pos[j+1]-ey,z=pos[j+2]-ez
         const end=ease((.027-y)/.135),back=ease((-.05-z)/.1)
         const side=Math.sign(x)
         if(k===3){
            pos[j]+=end*(.009*Math.sin(y*72)+.002)*side
            pos[j+1]-=Math.max(-y-.06,0)*(.62+.12*Math.sin(x*92))
            pos[j+2]-=back*end*.041
         }
         if(k===6){
            pos[j]+=end*(.011-.018*back)*side
            pos[j+1]-=Math.max(-y-.05,0)*1.12
            pos[j+2]+=end*(.039-.114*back)
         }
         if(k===5||k===9||k===4){
            const f=ease((.047-y)/.062)
            pos[j]*=1-f*(k===9?.176:.08)
            pos[j+1]+=Math.min(.062,Math.max(0,.026-y)*(k===4?.12:k===9?.54:.52))
            pos[j+2]+=f*(.018*back-.025*(1-back))
         }
         if(k===7){pos[j+1]-=Math.max(-y-.061,0)*.81;pos[j+2]-=end*back*.024}
         if(k===8){pos[j+1]-=Math.max(.018-y,0)*(.30+.32*side)}
      }
   }
   let n=pos.length/3,att=new Float32Array(n*5)
   for(let i=0;i<n;i++){att.set(norm.subarray(i*3,i*3+3),5*i);att.set(uv.subarray(2*i,2*i+2),5*i+3)}
   const selected=new Uint8Array(n),reduced=[]
   let old=0,newCount=0,maxError=0
   for(const p of ps){
      let ids=Uint32Array.from(decode(p.indices))
      if(name==='Fitted body')ids=filterSkin(ids,pos)
      const target=stages[name]*3
      old+=ids.length/3
      let out=ids,err=0
      if(ids.length>target){
         const flags=[]
         ;[out,err]=opt.simplifyWithAttributes(ids,pos,3,att,5,[.007,.007,.007,.08,.08],null,target,.05,flags)
         assert(out.length&&out.length%3===0)
      }
      // A collapsed thin patch can leave coincident triangles with opposite winding.
      // Keep one face per set of vertex indices, as required by the Blender mesh importer.
      const unique=new Set(),triangles=[]
      for(let f=0;f<out.length;f+=3){
         const tri=[out[f],out[f+1],out[f+2]]
         const key=tri.slice().sort((a,b)=>a-b).join(',')
         if(!unique.has(key)){unique.add(key);triangles.push(...tri)}
      }
      out=Uint32Array.from(triangles)
      maxError=Math.max(maxError,err)
      for(const i of out)selected[i]=1
      newCount+=out.length/3
      reduced.push(out)
   }
   const retained=[],rev=new Uint32Array(n)
   for(let i=0;i<n;i++)if(selected[i]){rev[i]=retained.length;retained.push(i)}
   const cache=new Map()
   function remap(i,morph=false){
      if(cache.has(i))return cache.get(i)
      const a=src.accessors[i],k=fields[a.type]
      assert.equal(a.count,n)
      const old=decode(i),values=new old.constructor(retained.length*k)
      for(let j=0;j<retained.length;j++)for(let d=0;d<k;d++)values[j*k+d]=old[retained[j]*k+d]
      const x=pack(a,values,34962,morph)
      cache.set(i,x)
      return x
   }
   for(let j=0;j<ps.length;j++){
      const p=ps[j],t=retained.length<=65535?5123:5125
      p.indices=pack({type:'SCALAR',componentType:t,min:[0]},typ[t].from(reduced[j],i=>rev[i]),34963)
      for(const key in p.attributes)p.attributes[key]=remap(p.attributes[key])
      for(const target of p.targets||[])for(const key in target)target[key]=remap(target[key],true)
   }
   oldFaces+=old;newFaces+=newCount;maps[name]=retained
   log.push({name,old,newCount,sourceVertices:n,vertices:retained.length,error:maxError})
 }
 {
   function world(i){
     const n=g.nodes[i];assert(!n.matrix)
     let t=new THREE.Matrix4().compose(new THREE.Vector3(...(n.translation||[0,0,0])),new THREE.Quaternion(...(n.rotation||[0,0,0,1])),new THREE.Vector3(...(n.scale||[1,1,1])))
     const parent=g.nodes.findIndex(v=>v.children?.includes(i))
     return parent<0?t:world(parent).multiply(t)
   }
   function identity(m){assert(m.elements.every((x,j)=>Math.abs(x-(j%5===0?1:0))<1e-5))}
   const s=g.skins[0],ibm=decode(s.inverseBindMatrices)
   for(const a of g.skins){assert.deepEqual(a.joints,s.joints);assert.deepEqual(decode(a.inverseBindMatrices),ibm)}
   const head=g.nodes.findIndex(n=>n.name==='mixamorigHead'),h=s.joints.indexOf(head)
   assert(h>=0)
   identity(world(head).multiply(new THREE.Matrix4().fromArray(ibm,16*h)))
   const hair=g.nodes.findIndex(n=>n.name==='Baked hair cards')
   if(first)assert(g.nodes[head].children.includes(hair))
   for(let i=0;i<g.nodes.length;i++)if(g.nodes[i].mesh!=null)identity(world(i))
   const names=g.meshes[first].extras.targetNames
   assert.equal(names.length,51)
   const all=[],zeroCache=new Map()
   for(const m of g.meshes){
     if(m.extras?.targetNames)assert.deepEqual(m.extras.targetNames,names)
     for(const p of m.primitives){
       const n=g.accessors[p.attributes.POSITION].count
       if(p.attributes.JOINTS_0==null){
         assert(m===g.meshes[0])
         let joints=new Uint16Array(n*4),weights=new Float32Array(n*4)
         for(let j=0;j<n;j++){joints[j*4]=h;weights[j*4]=1}
         p.attributes.JOINTS_0=pack({type:'VEC4',componentType:5123},joints,34962)
         p.attributes.WEIGHTS_0=pack({type:'VEC4',componentType:5126},weights,34962)
       }
       // UE's mixed-color glTF path uses FVector4f(1.0f) as fallback, i.e. (1,0,0,1).
       if(p.attributes.COLOR_0==null){
         p.attributes.COLOR_0=pack({type:'VEC4',componentType:5121,normalized:true},new Uint8Array(n*4).fill(255),34962)
         g.accessors[p.attributes.COLOR_0].normalized=true
       }
       if(!p.targets){
         if(!zeroCache.has(n))zeroCache.set(n,pack({type:'VEC3',componentType:5126,min:[0]},new Float32Array(n*3),34962))
         p.targets=names.map(()=>({POSITION:zeroCache.get(n)}))
       }
       all.push(p)
     }
   }
   g.materials=g.materials.slice(0,clothStart)
   const imageCount=first?10:8
   for(const a of ['textures','samplers','images'])g[a]=g[a].slice(0,imageCount)
   for(const key of ['extensionsUsed','extensionsRequired'])if(g[key]){g[key]=g[key].filter(k=>k!=='KHR_texture_transform');if(!g[key].length)delete g[key]}
   g.images.forEach(im=>{
      const v=src.bufferViews[im.bufferView],offset=v.byteOffset||0
      im.bufferView=add(bin.subarray(offset,offset+v.byteLength))
   })
   newFaces+=attachCostume(all,names)
   const nodes=[],remap=new Map()
   for(let j=0;j<g.nodes.length;j++)if(g.nodes[j].mesh==null){remap.set(j,nodes.length);nodes.push(g.nodes[j])}
   for(const n of nodes)if(n.children){
      n.children=n.children.filter(k=>remap.has(k)).map(k=>remap.get(k))
      if(!n.children.length)delete n.children
   }
   assert.equal(g.scenes.length,1)
   g.scenes[0].nodes=g.scenes[0].nodes.filter(k=>remap.has(k)).map(k=>remap.get(k))
   g.scenes[0].nodes.push(nodes.length)
   nodes.push({name:id,mesh:0,skin:0})
   g.nodes=nodes;g.meshes=[{name:id,primitives:all,extras:{targetNames:names},weights:Array(51).fill(0)}]
   g.skins=[s];s.joints=s.joints.map(k=>remap.get(k));s.skeleton=remap.get(s.skeleton)
 }
 for(const s of g.skins)s.inverseBindMatrices=pack(src.accessors[s.inverseBindMatrices],decode(s.inverseBindMatrices))
 g.buffers=[{byteLength:size}]
 g.asset.generator+=' + Seneschal Humanoit02 '+id
 const raw=Buffer.from(JSON.stringify(g)),json=Buffer.alloc(Math.ceil(raw.length/4)*4,32)
 raw.copy(json)
 let header=Buffer.alloc(20),chunk=Buffer.alloc(8)
 header.write('glTF');header.writeUInt32LE(2,4);header.writeUInt32LE(28+json.length+size,8)
 header.writeUInt32LE(json.length,12);header.write('JSON',16)
 chunk.writeUInt32LE(size);chunk.write('BIN\0',4)
 const file=Buffer.concat([header,json,chunk,...parts])
 assert.equal(file.byteLength,header.readUInt32LE(8))
 assert(newFaces>10000&&newFaces<90000)
 fs.writeFileSync(path.join(root,outDir,id+'.glb'),file,{flag:'wx'})
 fs.writeFileSync(path.join(root,outDir,id+'-map.json'),JSON.stringify(maps))
 fs.writeFileSync(path.join(root,outDir,id+'-lod.json'),JSON.stringify({id,oldFaces,newFaces,log},null,2))
 console.log(id,'triangles',newFaces,'bytes',file.length)
}
reduce().catch(e=>{console.error(e);process.exitCode=1})


function attachCostume(all,names){
  const weave=fs.readFileSync(path.join(base,'exports','CinderStreet.glb'))
  const end=20+weave.readUInt32LE(12),stock=JSON.parse(weave.subarray(20,end)),img=stock.images[10]
  const bv=stock.bufferViews[img.bufferView],offset=end+8+(bv.byteOffset||0)
  const source=g.images.push({...img,bufferView:add(weave.subarray(offset,offset+bv.byteLength))})-1
  const sampler=g.samplers.push(stock.samplers[stock.textures[10].sampler])-1
  const index=g.textures.push({name:'Town weave',source,sampler})-1
  let cursor=0,count=0
  function read(ctor,n){
     const result=new ctor(cloth.buffer,cloth.byteOffset+cursor,n)
     cursor+=ctor.BYTES_PER_ELEMENT*n
     return result
  }
  for(const rec of meta.parts){
     const {name,vertices:n,triangles:f}=rec
     assert(n>0&&f>0)
     const pbr=name==='Wool'?{baseColorTexture:{index},metallicFactor:0,roughnessFactor:.88}:
         {metallicFactor:.18,roughnessFactor:.53}
     const material=g.materials.push({name,doubleSided:true,pbrMetallicRoughness:pbr})-1
     const attrs={}
     for(const [key,type,componentType] of [['POSITION','VEC3',5126],['NORMAL','VEC3',5126],['TEXCOORD_0','VEC2',5126],['COLOR_0','VEC4',5126],['JOINTS_0','VEC4',5123],['WEIGHTS_0','VEC4',5126]]){
       const a=read(typ[componentType],n*fields[type])
       assert(a.every(Number.isFinite))
       if(key==='JOINTS_0')assert(a.every(v=>v<52))
       if(key==='WEIGHTS_0')for(let j=0;j<a.length;j+=4)assert(Math.abs(a[j]+a[j+1]+a[j+2]+a[j+3]-1)<.00001)
       attrs[key]=pack({type,componentType,min:key==='POSITION'?[0]:null},a,34962)
     }
     const idx=read(Uint32Array,f*3)
     assert(idx.every(i=>i<n))
     const indices=pack({type:'SCALAR',componentType:5125},idx,34963)
     const zero=pack({type:'VEC3',componentType:5126,min:[0]},new Float32Array(3*n),34962)
     all.push({attributes:attrs,indices,material,targets:names.map(()=>({POSITION:zero}))})
     count+=f
  }
  assert.equal(cursor,cloth.length)
  return count
}
