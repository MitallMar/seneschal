// Verify only terminal events of expected jobs. Keep identifiers, logs and raw replies private.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import {createHash} from 'node:crypto'
import {zstdDecompressSync} from 'node:zlib'
const text=file=>fs.readFileSync(file,'utf8').replace(/^\uFEFF/,'').trim()
const read=file=>JSON.parse(text(file))
const sha=file=>createHash('sha256').update(fs.readFileSync(file)).digest('hex')
const root=path.join(process.env.LOCALAPPDATA,'SeneschalDirect121')
const state=path.join(root,'state')
const outbox=path.join(state,'notify/outbox')
const owner=text(path.join(root,'owner.txt'))
const notes=fs.readdirSync(outbox).filter(p=>p.endsWith('.json')).map(p=>read(path.join(outbox,p)))
const ids=new Set()
const base='outputs/gearblind02-packets'
assert(fs.existsSync(base+'/new/locked.json'),'Freeze both keys first')
for(const series of process.argv.slice(2)){
  assert(['old','new'].includes(series))
  const dir=path.join(base,series)
  const run='outputs/gearblind0'+(series==='old'?1:2)
  const lock=read(dir+'/locked.json')
  assert.equal(sha(run+'/control.json'),lock.key)
  assert.equal(sha(run+'/items.json'),lock.items)
  const items=read(run+'/items.json')
  const report={}
  for(const [index,obj] of items.entries()){
    const packet=path.join(dir,'case'+(index+1))
    const id=text(packet+'/job.txt')
    assert.match(id,/^job-[a-f0-9]{32}$/)
    const loc=path.join(state,'jobs',id)
    const q=read(loc+'/request.json'),r=read(loc+'/result.json')
    assert.equal(q.job_id,id)
    assert.equal(r.job_id,id)
    assert.equal(q.request_key,owner+'-direct-gearblind02-'+series+'-'+(index+1))
    assert.equal(q.request_key,r.request_key)
    assert.equal(q.task.trim(),text(packet+'/task.txt'))
    assert.equal(q.vision.mode,'single_image')
    assert.equal(q.input_files.length,1)
    const digest=sha(packet+'/views.png')
    assert.equal(q.input_files[0].sha256.toLowerCase(),digest)
    assert.equal(sha(path.join(loc,q.input_files[0].stored_as)),digest)
    assert(r.terminal && r.state==='succeeded' && r.steps===1 && r.usage.settlement_events===1)
    assert.equal(r.executor.provider,'deepseek-official')
    assert.equal(r.executor.model,'deepseek-flash')
    assert(r.limits.max_steps.applied && r.limits.max_steps.requested===100)
    assert(r.limits.max_output_tokens.applied && r.limits.max_output_tokens.requested===65536)
    const sid=r.executor.session_id
    assert(!ids.has(sid))
    ids.add(sid)
    const receipt=notes.filter(n=>n.job_id===id)
    assert.equal(receipt.length,1)
    const [n]=receipt
    assert(n.thread_id===owner && n.stage==='terminal' && n.attempts===1 && n.status==='delivered' && n.receipt.queued)
    const folder='--'+path.resolve(r.result_dir).replace(/[^a-zA-Z0-9]+/g,'-')+'--'
    const log=fs.readFileSync(path.join(process.env.USERPROFILE,'.dsh/sessions',folder,sid,'session.v4.jsonl.zstd'))
    const events=zstdDecompressSync(log,{maxOutputLength:64*1024*1024}).toString().trim().split('\n').map(l=>JSON.parse(l))
    const all=t=>events.filter(e=>e.type===t).map(e=>e.data)
    for(const t of ['turn/start','step/start','assistant/message','request/context'])assert.equal(all(t).length,1)
    assert.equal(all('request/context')[0].provider,r.executor.provider)
    assert.equal(all('tool/call').length+all('assistant/attempt').length,0)
    const users=all('user/message').filter(m=>m.source.kind==='user')
    assert.equal(users.length,1)
    assert.deepEqual(users[0].content.map(p=>p.type),['text','image'])
    const ref=users[0].content[1].attachment
    if(series==='new' && obj.id==='reel' && digest==='000cfff739a512d5f9d46adfa51a477f1286c0583ddbd992581cb8991caeda38'){
      const jpg='eaa2ef0656c4e34c24cbfae855bc94476501d9a2f3cd6fcfba1c99330aa5dcec'
      assert.equal(ref.attachmentId,'sha256:'+jpg)
      assert.equal(sha(path.join(process.env.USERPROFILE,'.dsh/attachments/v1/objects/ea',jpg)),jpg)
      assert(ref.width===2048 && ref.height===2048 && ref.mediaType==='image/jpeg')
      console.log('reel: verified stored JPEG, compare all four quadrants with verify.py')
    }else assert.equal(ref.attachmentId,'sha256:'+digest)
    let response=r.answer.text.trim()
    // The recorded greave reply closed its outer object after R. Only repair
    // this exact reviewed string. Reject all other malformed submissions.
    if(series==='new' && obj.id==='greave' &&
       createHash('sha256').update(response).digest('hex')==='183fd167888056c9082cbe4d9f1a05fd3aec9f7e046a4f171b5497bd86fae654'){
      assert.equal(response[347],'}')
      response=response.slice(0,347)+response.slice(348)
      console.log('greave: one reviewed closing brace removed for parsing')
    }
    const answer=JSON.parse(response.replace(/^```(?:json)?\s*/i,'').replace(/\s*```$/,''))
    assert.deepEqual(Object.keys(answer).sort(),['B','F','L','R','fix'])
    const grade=Array.from('FLBR',slot=>{
      const {grade,seen}=answer[slot]
      assert(['P','X','U'].includes(grade) && typeof seen==='string' && seen.trim())
      return grade
    }).join('')
    const u=r.usage
    const stats={ms:r.duration_ms,fresh:u.uncached_input_tokens,cache:u.cache_read_tokens,output:u.output_tokens,total:u.total_tokens}
    assert.equal(stats.fresh+stats.cache+stats.output,stats.total)
    report[obj.id]={grade,why:Array.from('FLBR',s=>answer[s].seen),proposal:answer.fix??null,stats}
  }
  const target=dir+'/direct.json'
  if(fs.existsSync(target))assert.deepEqual(read(target),report)
  else fs.writeFileSync(target,JSON.stringify(report,null,2)+'\n',{flag:'wx'})
  console.log(series,Object.keys(report).length,'sessions verified')
}
