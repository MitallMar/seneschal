import assert from 'node:assert/strict'
import {pathToFileURL} from 'node:url'
import path from 'node:path'
const v = await import(pathToFileURL(path.resolve(process.argv[2], 'lib/vision.js')))
const selection = {provider: 'p', model: 'm'}
const services = {attachments: {admitPromptContent() {}}, llm: {}}
const ctx = {get: key => services[key]}
assert.equal(v.visionRuntimeAvailable(ctx), false)
let inputModalities
services.llm.resolveModelInfo = async (provider, model) => {
  assert.deepEqual({provider, model}, selection)
  return {inputModalities}
}
assert.equal(v.visionRuntimeAvailable(ctx), true)
await assert.rejects(v.assertVisionCapability(ctx, selection), {code:'VISION_MODEL_CAPABILITY_UNKNOWN'})
inputModalities = ['text']
await assert.rejects(v.assertVisionCapability(ctx, selection), {code:'VISION_MODEL_UNSUPPORTED'})
inputModalities.push('image')
await v.assertVisionCapability(ctx, selection)
console.log('SDK contract checks passed')
