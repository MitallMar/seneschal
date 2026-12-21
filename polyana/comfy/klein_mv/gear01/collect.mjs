// Only read terminal data after sealing the independent review.
import {verify} from '../direct/collect.mjs'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {createHash} from 'node:crypto'
const text=f=>fs.readFileSync(f,'utf8').trim()
const read=f=>JSON.parse(text(f))
const sha=f=>createHash('sha256').update(fs.readFileSync(f)).digest('hex')
const run='outputs/gear07a', packet=run+'-review'
const lock=read(run+'/locked.json')
assert.equal(sha(run+'/locked.json'),'b31c105fee6e505ff0c22976d4de4ba6a58acdf91d2140d390b4411781928152')
for(const [file,k] of [[run+'/items.json','items'],[run+'/control.json','control'],[packet+'/inputs.json','packets']]){
  assert.equal(sha(file),lock[k].toLowerCase())
}
const inputs=read(packet+'/inputs.json')
const results={}
for(const [i,row] of read(run+'/items.json').entries()){
  const dir=packet+'/case'+(i+1)
  const k=row.id
  assert.equal(sha(dir+'/task.txt'),inputs[k].task)
  assert.equal(sha(dir+'/views.png'),inputs[k].image)
  const {r}=verify(text(dir+'/job.txt'),'direct-gear07a-'+(i+1),text(dir+'/task.txt'),dir)
  const u=r.usage
  const stats={ms:r.duration_ms,fresh:u.uncached_input_tokens,cache:u.cache_read_tokens,output:u.output_tokens,total:u.total_tokens}
  assert.equal(stats.total,stats.fresh+stats.cache+stats.output)
  results[k]={audit:JSON.parse(r.answer.text),stats}
}
assert.equal(Object.keys(results).length,7)
const dest=packet+'/direct.json'
if(fs.existsSync(dest))assert.deepEqual(read(dest),results)
else fs.writeFileSync(dest,JSON.stringify(results,null,2)+'\n',{flag:'wx'})
console.log('Verified seven distinct single-step sessions, requests, image attachments and deliveries')
