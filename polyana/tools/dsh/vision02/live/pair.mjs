// Only loaded inside the isolated test worker. Keep the SDK transport,
// authentication, provider, usage reporting and output limit intact.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'

const state = process.env.CODEX_DSH_BRIDGE_STATE
const lab = path.join(process.env.LOCALAPPDATA,'SeneschalVision121')
const relative = path.relative(lab, state).replaceAll('\\','/')
assert(/^(loopback\w+\/)?state$/.test(relative))
const remote = relative==='state'
const trial=path.join(lab,'trial')
const fixture=fs.readFileSync(path.join(trial,'sample.png'))
const fingerprint=createHash('sha256').update(fixture).digest('hex')
const original=globalThis.fetch
const prompt='If you see an image, return JSON with code (the top line) and shapes (left to right list of lowercase English [color,shape] pairs). If you see the text marker only, reply MARKER. Do not use tools.'
globalThis.fetch=async function(url,init){
  if(typeof init?.body!=='string'||!init.body.includes('PAIR_TRIAL_V1'))return original(url,init)
  const endpoint=new URL(typeof url==='string'?url:url.url??url.href)
  assert.equal(endpoint.pathname,'/v1/chat/completions')
  assert(remote ? endpoint.origin==='https://router.huggingface.co' : endpoint.hostname==='127.0.0.1')
  const source=JSON.parse(init.body)
  assert.equal(source.model,'deepseek-ai/DeepSeek-V4.1-Flash-1214:sail-research')
  assert(!source.tools?.length && source.stream===true && source.max_completion_tokens===65536)
  const parts=source.messages.filter(m=>m.role==='user').flatMap(m=>m.content)
  const images=parts.filter(p=>p.type==='image_url')
  const vision=init.body.includes('PAIR_TRIAL_V1_IMAGE')
  assert.equal(images.length,vision?1:0)
  if(vision)assert.equal(images[0].image_url.url,'data:image/png;base64,'+fixture.toString('base64'))
  else assert(init.body.includes('PAIR_TRIAL_V1_CONTROL'))
  const messages=[{role:'system',content:'You are a concise assistant.'},{role:'user',content:[
    {type:'text',text:prompt},vision?images[0]:{type:'text',text:'MARKER'}
  ]}]
  const {model,stream,stream_options,max_completion_tokens}=source
  const body=JSON.stringify({model,stream,stream_options,max_completion_tokens,messages})
  const proof={vision,sha256:vision?fingerprint:null,bytes:Buffer.byteLength(body)}
  fs.writeFileSync(path.join(state,vision?'pair-image.json':'pair-control.json'),JSON.stringify(proof),{flag:'wx'})
  init.body=body
  return original(url,init)
}
