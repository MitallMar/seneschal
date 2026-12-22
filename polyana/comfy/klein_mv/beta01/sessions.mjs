// Verify official Direct results and blind input identity. No submissions.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import {createHash} from 'node:crypto'
import {zstdDecompressSync} from 'node:zlib'
const read=f=>fs.readFileSync(f,'utf8').trim()
const json=f=>JSON.parse(read(f))
const hash=f=>createHash('sha256').update(fs.readFileSync(f)).digest('hex')
const lab='outputs/gear07beta'
const lock=json(lab+'/control-lock.json')
assert.equal(lock.ratings,hash(lab+'/blind.json'))
assert.equal(lock.mapping,hash(lab+'/mapping.json'))
const bd=path.join(process.env.LOCALAPPDATA,'SeneschalDirect121')
const owner=read(path.join(bd,'owner.txt'))
const sessions=new Set()
const reports=[]
for(let i=1;i<=7;i++){
  const d=lab+'/beta4/case'+i
  const job=read(d+'/job.txt')
  assert.match(job,/^job-[a-f0-9]{32}$/)
  const dir=path.join(bd,'state/jobs',job)
  const q=json(dir+'/request.json'),r=json(dir+'/result.json')
  assert.equal(q.job_id,job)
  assert.equal(r.job_id,job)
  assert.equal(q.request_key,owner+'-direct-gear07beta-'+i)
  assert.equal(r.request_key,q.request_key)
  assert.equal(q.task.trim(),read('outputs/gear07a-review/case'+i+'/task.txt'))
  assert(!q.notification_binding && q.vision.mode==='single_image' && q.input_files.length===1)
  const digest=hash(d+'/views.png')
  assert.equal(digest,json(lab+'/locked-inputs.json')[i])
  assert.equal(hash(path.join(dir,q.input_files[0].stored_as)),digest)
  assert.equal(q.input_files[0].sha256.toLowerCase(),digest)
  assert(r.terminal && r.state==='succeeded' && r.steps===1)
  assert(r.limits.max_steps.applied && r.limits.max_steps.requested===100)
  assert(r.limits.max_output_tokens.applied && r.limits.max_output_tokens.requested===65536)
  const sid=r.executor.session_id
  sessions.add(sid)
  const folder='--'+path.resolve(r.result_dir).replace(/[^a-zA-Z0-9]+/g,'-')+'--'
  const log=fs.readFileSync(path.join(process.env.USERPROFILE,'.dsh/sessions',folder,sid,'session.v4.jsonl.zstd'))
  const entries=zstdDecompressSync(log,{maxOutputLength:64*1024*1024}).toString().trim().split('\n').map(l=>JSON.parse(l))
  const all=t=>entries.filter(e=>e.type===t).map(e=>e.data)
  for(const t of ['turn/start','step/start','assistant/message','request/context'])assert.equal(all(t).length,1)
  assert.equal(all('tool/call').length+all('assistant/attempt').length,0)
  assert.equal(all('request/context')[0].provider,'deepseek-official')
  assert.equal(all('request/context')[0].model,'deepseek-flash')
  const users=all('user/message').filter(m=>m.source.kind==='user')
  assert.equal(users.length,1)
  assert.deepEqual(users[0].content.map(b=>b.type),['text','image'])
  assert.equal(users[0].content[1].attachment.attachmentId,'sha256:'+digest)
  const u=r.usage
  reports.push({answer:r.answer.text,ms:r.duration_ms,fresh:u.uncached_input_tokens,cache:u.cache_read_tokens,output:u.output_tokens,total:u.total_tokens})
}
assert.equal(sessions.size,7)
const file=lab+'/direct.json'
if(fs.existsSync(file))assert.deepEqual(json(file),reports)
else fs.writeFileSync(file,JSON.stringify(reports,null,2),{flag:'wx'})
console.log('Verified seven separate Direct sessions with their original task and beta image.')
