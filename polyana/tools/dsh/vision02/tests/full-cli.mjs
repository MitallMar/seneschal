import path from 'node:path'
import fs from 'node:fs'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import assert from 'node:assert/strict'
import { makeWorker } from './helpers/worker-harness.mjs'
const tests=path.dirname(fileURLToPath(import.meta.url))
const run=fs.mkdtempSync(path.join(tests,'full-'))
const stateDir=path.join(run,'state')
const worker=await makeWorker({stateDir})
try {
 for(const type of ['png','jpg','text']){
  const result=path.join(run,'result-'+type)
  worker.setResultDir(result)
  const input=path.resolve(tests,type==='jpg'?'fixtures/vision-jpeg.jpg':'fixtures/vision-png.png')
  const args=['-NoProfile','-NonInteractive','-File',path.resolve(tests,'../bin/dsh-bridge.ps1'),'submit','-Key','offline-'+type,'-Task','Describe the selected attachment','-ResultDir',result,'-StateDir',stateDir,'-Executor','dsh','-InputFile',input]
  if(type!=='text')args.push('-Vision')
  const initial=worker.capture.followups.length
  const p=spawnSync('powershell.exe',args,{encoding:'utf8',timeout:30000,windowsHide:true})
  if(p.status!==0)throw Error([p.status,p.stdout,p.stderr].join(' ').slice(0,600))
  const job=JSON.parse(p.stdout)
  assert.ok(job.ok && /^job-[0-9a-f]{32}$/.test(job.job_id))
  const done=path.join(stateDir,'jobs',job.job_id,'result.json')
  for(let n=0;n<150&&!fs.existsSync(done);n++)await new Promise(r=>setTimeout(r,100))
  const status=JSON.parse(fs.readFileSync(done,'utf8'))
  assert.equal(status.state,'succeeded',JSON.stringify(status.errors))
  assert.equal(worker.capture.followups.length,initial+1)
  const parts=worker.capture.followups.at(-1).content
  assert.deepEqual(parts.map(x=>x.type),type==='text'?['text']:['text','image'])
  if(type!=='text')assert.deepEqual(worker.capture.decodedBytes.at(-1),fs.readFileSync(input))
  console.log('PASS client CLI -> isolated queue -> offline followup',type)
 }
} finally {await worker.stop()}
