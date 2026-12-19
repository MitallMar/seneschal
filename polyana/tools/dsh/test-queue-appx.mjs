import assert from 'node:assert/strict'
import { registeredCodex } from './queue-appx.mjs'
import path from 'node:path'

const root = path.resolve('fake package store')
const env = {SystemRoot: root, LOCALAPPDATA: root}
const old = path.join(root, 'v1/app/resources/codex.exe')
const current = path.join(root, 'v2/app/resources/codex.exe')
let answer = old
let calls = 0
const resolve = () => registeredCodex(env, (cmd,args,opts) => {
  ++calls
  assert.equal(path.basename(cmd),'powershell.exe')
  assert.equal(path.basename(args.at(-1)),'resolve-codex.ps1')
  assert.equal(opts.shell,false)
  return { status: 0, stdout: answer + '\r\n' }
}, p => ({isFile: () => p === old || p === current}))
assert.equal(resolve(),old)
answer = current
assert.equal(resolve(),current) // previous version still exists
answer = path.join(root,'unregistered/codex.exe')
assert.equal(resolve(),null)
answer = old + '\n' + current
assert.equal(resolve(),null)
answer = current
assert.equal(resolve(),current)
assert.equal(calls,5)
assert.equal(registeredCodex(env,()=>({status:1,stdout:old})),null)
assert.equal(registeredCodex(env,()=>{throw Error('timeout')}),null)
console.log('PASS upgrade, unavailable package, invalid output, recovery, timeout')
