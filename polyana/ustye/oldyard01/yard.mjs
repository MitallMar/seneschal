import path from "node:path"
import fs from "node:fs"
import {pathToFileURL} from "node:url"
const dest=process.argv[2]||"C:/Polyana/Dolya/art/OldYard01"
const {RootcauseWasm}=await import(pathToFileURL(process.argv[3]||"C:/Polyana/Tools/Rootcause/3c993c50/pkg/rootcause.mjs"))
const rc=await RootcauseWasm.init(), records=[]
for (let i=0;i<8;i++){
 rc.reset()
 const id="rim"+i,script='units("m"); seed('+(8657+23*i+(i===5?1:0))+'); target("godot4"); '+id+' = rock("'+(i%3?'limestone':'basalt')+'", size_m=3.0, joints='+(2+i%4)+', moss=0, burial=0.28, resolution='+(12+2*(i%3))+')'
 const stats=rc.eval(script).changed[0]
 if(!stats.triangles||stats.rock_boundary_edges||stats.wood_nm)throw Error(id)
 fs.writeFileSync(path.join(dest,'source',id+'.glb'),Buffer.from(rc.exportBytes(id,'glb','godot4')))
 records.push({id,script,stats})
}
fs.writeFileSync(path.join(dest,'source','bank.json'),JSON.stringify(records,null,2))
console.log("Rootcause",new Set(records.map(x=>x.stats.geometry_hash)).size,records.reduce((a,x)=>a+x.stats.triangles,0))
for(let i=0;i<3;i++){
 rc.reset()
 const id="tree"+i,script='units("m");seed('+(126+i*7)+');target("godot4");'+id+' = tree("'+(['scots_pine','silver_birch','norway_spruce'][i])+'",height='+(i===2?9:13.5)+',age=0.85)'
 const stats=rc.eval(script).changed[0]
 if(!stats.triangles)throw Error(id)
 const buf=Buffer.from(rc.exportBytes(id,'glb','godot4'))
 fs.writeFileSync(path.join(dest,'source',id+'.glb'),buf)
 const g=JSON.parse(buf.toString('utf8',20,20+buf.readUInt32LE(12)))
 console.log(id,stats.triangles,g.meshes.length,g.meshes[0].primitives.length,g.nodes.filter(n=>n.mesh!==undefined).map(n=>n.name))
}
