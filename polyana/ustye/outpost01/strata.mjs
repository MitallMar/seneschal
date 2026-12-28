/* Bedrock and clasts. Use the same WASM build as Old Yard, strict topology gate. */
import fs from 'node:fs'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
const out=path.join(process.argv[2],'Source','Strata')
fs.mkdirSync(out,{recursive:true})
const {RootcauseWasm}=await import(pathToFileURL(process.argv[3]||'C:/Polyana/Tools/Rootcause/3c993c50/pkg/rootcause.mjs'))
const rc=await RootcauseWasm.init(), records=[]
for(let i=0;i<24;i++){
 let id='stone'+i,kind=['limestone','basalt','sandstone'][i%3]
 for(let trial=0;trial<20;trial++){
  rc.reset()
  let s=13745+i*73+trial
  let code='units("m");seed('+s+');target("godot4");'+id+' = rock("'+kind+'", size_m=3.0, joints='+(2+i%4)+', moss=0, burial=0.25, resolution='+(i<8?9:i<16?13:19)+')'
  let a=rc.eval(code).changed[0]
  if(!a.triangles||a.rock_boundary_edges||a.wood_nm)continue
  let data=Buffer.from(rc.exportBytes(id,'glb','godot4'))
  fs.writeFileSync(path.join(out,id+'.glb'),data)
  records.push({id,code,triangles:a.triangles,hash:a.geometry_hash})
  break
 }
 if(records.length!==i+1)throw Error(id)
}
if(new Set(records.map(x=>x.hash)).size!==records.length)throw Error('repeated sample')
fs.writeFileSync(path.join(out,'bank.json'),JSON.stringify(records,null,2))
console.log(records.map(r=>r.triangles))
