// Independent, read-only accounting of the isolated Direct worker's 28 requests.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import {createHash} from 'node:crypto'
import {zstdDecompressSync} from 'node:zlib'
const read=f=>fs.readFileSync(f,'utf8').trim()
const json=f=>JSON.parse(read(f))
const sha=f=>createHash('sha256').update(fs.readFileSync(f)).digest('hex')
const root=path.join(process.env.LOCALAPPDATA,'SeneschalDirect121')
const owner=read(path.join(root,'owner.txt'))
const jobs=new Set(),sessions=new Set()
let total=0
for(let i=1;i<=7;i++)for(let n=0;n<=3;n++){
  const dir='outputs/gear07b/case'+i+'/v'+n
  const job=read(dir+'/job.txt')
  assert.match(job,/^job-[a-f0-9]{32}$/)
  const loc=path.join(root,'state/jobs',job)
  const req=json(loc+'/request.json'),res=json(loc+'/result.json')
  assert.equal(req.job_id,job)
  assert.equal(res.job_id,job)
  assert.equal(req.request_key,owner+'-direct-gear07b-'+i+'-'+n)
  assert.equal(req.request_key,res.request_key)
  assert.equal(req.task.trim(),read(dir+'/task.txt'))
  assert(!req.notification_binding)
  assert.equal(req.vision.mode,'single_image')
  assert.equal(req.input_files.length,1)
  const digest=sha(dir+'/views.png')
  assert.equal(sha(path.join(loc,req.input_files[0].stored_as)),digest)
  assert.equal(req.input_files[0].sha256.toLowerCase(),digest)
  assert(res.terminal && res.state==='succeeded' && res.steps===1)
  assert(res.limits.max_steps.applied && res.limits.max_steps.requested===100)
  assert(res.limits.max_output_tokens.applied && res.limits.max_output_tokens.requested===65536)
  const sid=res.executor.session_id
  jobs.add(job);sessions.add(sid)
  const folder='--'+path.resolve(res.result_dir).replace(/[^a-zA-Z0-9]+/g,'-')+'--'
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
  assert.deepEqual(json(dir+'/usage.json').usage,res.usage)
  total+=res.usage.total_tokens
}
assert.equal(sessions.size,28)
assert.equal(jobs.size,28)
console.log('Verified',sessions.size,'isolated sessions with one attached sheet each. Tokens',total)
