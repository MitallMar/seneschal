// Read-only evidence from this lab only. No raw messages or session identifiers emitted.
import fs from 'node:fs'
import path from 'node:path'
import {zstdDecompressSync} from 'node:zlib'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
const direct=process.argv.includes('--direct')
if(direct && process.argv.includes('--draft')) throw Error('Support draft is only for the Sail case')
const root=path.join(process.env.LOCALAPPDATA,direct?'SeneschalDirect121':'SeneschalVision121')
const sessions=path.join(process.env.USERPROFILE,'.dsh/sessions')
const read=p=>JSON.parse(fs.readFileSync(p,'utf8').replace(/^\uFEFF/,''))
const owner=fs.readFileSync(path.join(root,'owner.txt'),'utf8').trim()
const state=path.join(root,'state')
const notifications=path.join(state,'notify')
const targets=read(path.join(notifications,'targets.json')).targets
assert.deepEqual(targets.map(t=>t.thread_id),[owner])
const box=path.join(notifications,'outbox')
const notes=fs.readdirSync(box).filter(n=>n.endsWith('.json')).map(n=>read(path.join(box,n)))
const jobs=path.join(state,'jobs')
// The Direct worker also serves later experiments with different answer schemas.
// Select the two original requests before reading results or counting receipts.
const smokeKeys=new Set(['official01','plain01'].map(key=>owner+'-'+key))
const selected=fs.readdirSync(jobs).filter(job=>!direct ||
  smokeKeys.has(read(path.join(jobs,job,'request.json')).request_key))
const unique=new Set(), ids=new Set()
const failures=[]
const totals={ms:0,fresh:0,cached:0,output:0,tokens:0}
for(const job of selected){
  const dir=path.join(jobs,job)
  const r=read(path.join(dir,'result.json')), q=read(path.join(dir,'request.json'))
  assert(r.terminal && r.job_id===job && q.job_id===job && q.request_key===r.request_key)
  assert(r.request_key.startsWith(owner+'-') && !unique.has(r.request_key))
  unique.add(r.request_key)
  const key=r.request_key.slice(owner.length+1)
  const n=notes.filter(x=>x.job_id===job)
  assert.equal(n.length,1)
  const [note]=n
  assert(note.thread_id===owner && note.stage==='terminal' && note.attempts===1 && note.status==='delivered')
  assert(note.receipt.queued && note.receipt.exit_code===0)
  const sid=r.executor.session_id
  assert(!ids.has(sid) && /^session-[a-f0-9-]+$/.test(sid))
  ids.add(sid)
  assert.equal(r.executor.provider,direct?'deepseek-official':'hf-sail')
  const folder='--'+path.resolve(r.result_dir).replace(/[^a-zA-Z0-9]+/g,'-')+'--'
  const log=fs.readFileSync(path.join(sessions,folder,sid,'session.v4.jsonl.zstd'))
  const events=zstdDecompressSync(log,{maxOutputLength:64*1024*1024}).toString().trim().split('\n').map(l=>JSON.parse(l))
  const all=type=>events.filter(e=>e.type===type).map(e=>e.data)
  assert.equal(all('turn/start').length,1)
  assert.equal(all('step/start').length,r.steps)
  assert.equal(all('sandbox/mode')[0].mode,'workspace-write')
  const calls=all('tool/call').map(c=>c.name)
  const users=all('user/message')
  assert.equal(users[0].source.kind,'user')
  assert.equal(users.filter(m=>m.source.kind==='user').length,1)
  if(direct){
    assert.equal(r.executor.model,'deepseek-flash')
    assert.equal(r.state,'succeeded')
    assert.equal(r.steps,1)
    assert.equal(all('assistant/message').length,1)
    assert.equal(all('assistant/attempt').length,0)
    assert.deepEqual(calls,[])
    assert.equal(all('request/context').length,1)
    const [context]=all('request/context')
    assert.equal(context.provider,r.executor.provider)
    assert.equal(context.model,r.executor.model)
    assert.equal(path.resolve(r.result_dir),path.join(root,'results',q.request_key))
    assert.deepEqual(users[0].content.map(p=>p.type),q.vision?['text','image']:['text'])
    if(key==='official01'){
      const digest=file=>createHash('sha256').update(fs.readFileSync(path.join(root,file))).digest('hex')
      assert.equal(digest('verifier/expected.json'),'a83ca7c0958fcc9f13876c212934a957f4aa3584e0b62d760bf29495d3ee9f67')
      assert.equal(digest('trial/sample.png'),'e7b50cea03404c5e9d7a8b215ab098e6783129cb04e7fe9b2c59e1b1f25e4235')
      assert.equal(q.vision.mode,'single_image')
      assert.equal(q.input_files[0].sha256.toLowerCase(),digest('trial/sample.png'))
      const code=read(path.join(root,'verifier/expected.json')).code
      assert(!JSON.stringify(q).includes(code))
      assert(!JSON.stringify(all('system/message')).includes(code))
    }
  }
  if(q.vision){
    const ask=key==='ask01'
    assert.deepEqual(calls,ask?['request_image']:[])
    assert.deepEqual(users[0].content.map(b=>b.type),ask?['text']:['text','image'])
    const message=ask?all('tool/result')[0].message:users[0]
    assert(!message.isError)
    const img=message.content.find(c=>c.type==='image').attachment
    const hash=createHash('sha256').update(fs.readFileSync(path.join(dir,q.input_files[0].stored_as))).digest('hex')
    assert.equal(img.attachmentId,'sha256:'+hash)
    const expected=read(path.join(root,ask?'ask':'','verifier/expected.json'))
    assert(!JSON.stringify(users).includes(expected.code))
    if(key==='single01') assert.equal(users.length,1)
    if(r.state==='succeeded') {
      const answer=JSON.parse(r.answer.text)
      assert.equal(answer.code,expected.code)
      assert.deepEqual(answer.shapes,expected.shapes)
    }else {
      assert.equal(r.errors[0].status,400)
      const requestId=all('assistant/attempt').flatMap(a=>a.stream).map(s=>s.chunk?.reason?.failure?.requestId).filter(Boolean)
      assert.equal(requestId.length,1)
      assert.match(requestId[0],/^Root=1-[a-f0-9]{8}-[a-f0-9]{24}$/i)
      failures.push([r.finished_at,key,img.mediaType,img.bytes,requestId[0]].join(' | '))
    }
  }else if(key==='plain01'){
    assert.equal(r.answer.text.trim(),'745')
    assert.deepEqual(calls,[])
  }else if(key==='paircontrol'){
    assert.equal(r.answer.text.trim(),'MARKER')
    assert.deepEqual(calls,[])
  }else assert(calls.every(t=>t==='inspect_trial'))
  if(direct || key.startsWith('pair')){
    assert.equal(q.constraints.max_steps,100)
    assert.equal(q.constraints.max_output_tokens,65536)
    assert(r.limits.max_steps.applied && r.limits.max_output_tokens.applied)
  }
  const u=r.usage
  assert.equal(u.settlement_events,r.steps)
  totals.ms+=r.duration_ms
  totals.fresh+=u.uncached_input_tokens
  totals.cached+=u.cache_read_tokens
  totals.output+=u.output_tokens
  totals.tokens+=u.total_tokens
  console.log(key,r.errors[0]?.code??r.state,r.steps,q.constraints.max_steps,r.duration_ms,u.total_tokens,calls.length,note.receipt.resume_status,fs.existsSync(path.join(notifications,note.notification_id+'.ack')))
}
assert.equal(unique.size,direct?notes.filter(n=>selected.includes(n.job_id)).length:notes.length)
if(direct) assert.deepEqual(unique,smokeKeys)
console.log(totals)
if(process.argv.includes('--draft')){
  assert.equal(new Set(failures.map(f=>f.split(' | ').at(-1))).size,failures.length)
  const draft = `# Image requests rejected by Sail Research via Hugging Face Inference Providers

Please check these request IDs and identify the parameter or image validation stage rejected by the upstream worker. Does this deployment accept inline image_url data URLs for this checkpoint through the HF router?

POST https://router.huggingface.co/v1/chat/completions
Model deepseek-ai/DeepSeek-V4.1-Flash-1214:sail-research
HTTP 400 invalid_request_error, param null, code null. "The worker rejected the request. Check its input and parameters."

Each test used a new session and one synthetic RGB image, 1024 x 480. The first three cases tried PNG, JPEG, and PNG without a second runtime context message. In ask01 the text-only step called a tool successfully, then the image returned by that tool triggered the error. In pairimage we reduced the payload to a system string and one user message with text followed by image_url.url (data:image/png;base64,...), model, stream, stream_options and max_completion_tokens. The same envelope with a text marker instead of the image succeeded. The local adapter's PNG decoded byte-for-byte before transmission. We cannot see how the router forwarded it.

UTC completion | case | MIME | bytes | request ID
--- | --- | --- | --- | ---
${failures.sort().join('\n')}
`
  fs.writeFileSync(path.join(root,'support-draft.md'),draft,{flag:'wx'})
}
