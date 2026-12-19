// Khronos glTF Validator installed in <lab>/scripts, not in the original repo.
const fs=require('node:fs'),path=require('node:path')
const root=path.resolve(process.argv[2])
const v=require('node:module').createRequire(path.join(root,'scripts','package.json'))('gltf-validator')
async function run(id){
 if(!/^[a-zA-Z0-9_]+$/.test(id))throw Error('name')
 const r=await v.validateBytes(fs.readFileSync(path.join(root,'exports',id+'.glb')),{maxIssues:20000})
 fs.writeFileSync(path.join(root,'logs','validate_'+id+'.json'),JSON.stringify(r,null,2))
 const list={}
 for (const e of r.issues.messages)if(e.severity<2)list[e.code]=(list[e.code]||0)+1
 console.log(id,r.info.totalTriangleCount,r.issues.numErrors,r.issues.numWarnings,r.issues.truncated,list)
}
;(async()=>{for(const id of process.argv.slice(3))await run(id)})().catch(e=>{console.error(e);process.exitCode=1})
