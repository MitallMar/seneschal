// Build an offline viewer from the reviewed local sources only.
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
const read=p=>readFileSync(new URL(p,import.meta.url),'utf8');
const plain=p=>read(p).replace(/^import .*?;\s*$/gm,'').replace(/^export \{.*?\};/gm,'').replace(/^export /gm,'');
const worker=plain('solver.mjs');
if(/<\/script/i.test(worker))throw Error('unexpected script terminator');
const source='const compile=(()=>{\n'+worker+'\nreturn compile;})();\n'+plain('smoke.mjs')+'\n'+plain('cases.mjs');
const html=read('viewer.html').replace('/*MODULES*/',()=>source);
const out=resolve(process.argv[2]||'Route01.html');
writeFileSync(out,html);
console.log(out);
