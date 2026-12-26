import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
import path from 'node:path';
const target = process.argv[2] ?? 'C:/Polyana/Dolya/art/Strata01';
const {RootcauseWasm} = await import(pathToFileURL(process.argv[3] ?? 'C:/Polyana/Tools/Rootcause/3c993c50/pkg/rootcause.mjs'));
const rc = await RootcauseWasm.init();
const table = [];
for(const [k,rock] of ['limestone','sandstone','basalt'].entries()){
  for(let i=0;i<9;i++){
    rc.reset();
    const id = 'r'+k+i;
    const script = 'units("m"); seed('+(3262+k*173+i*37)+'); target("godot4"); '+id+' = rock("'+rock+'", size_m=4.2, joints=3, moss=0, burial=0.24, resolution='+(20+i%3*3)+')';
    const stats = rc.eval(script).changed[0];
    const bytes = Buffer.from(rc.exportBytes(id,'glb','godot4'));
    const gltf=JSON.parse(bytes.toString('utf8',20,20+bytes.readUInt32LE(12)));
    if(stats.rock_boundary_edges || stats.wood_nm || !stats.triangles || gltf.nodes.length!==1) throw Error(id);
    fs.writeFileSync(path.join(target,'Etude/kits',id+'.glb'),bytes);
    table.push({id,rock,script,stats});
  }
}
fs.writeFileSync(path.join(target,'source/rocks.json'),JSON.stringify(table,null,2));
console.log('Rootcause',table.length,new Set(table.map(x=>x.stats.geometry_hash)).size,'shapes',table.reduce((s,x)=>s+x.stats.triangles,0),'triangles');
