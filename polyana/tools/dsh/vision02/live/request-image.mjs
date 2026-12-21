// Test-only intervention in the stopped laboratory profile. No path argument
// can reach the tool. Its only capability is returning one pre-admitted image.
import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'

function registerImageRequest(ctx, image) {
  if (image?.type !== 'image' || !image.attachment?.attachmentId) throw Error('Missing fixture')
  let used = false
  const empty = {type:'object', properties:{}, additionalProperties:false}
  ctx.tools.register({
    name:'request_image',
    description:'Request the one test picture from the examiner. Returns the image itself. No arguments.',
    parameters:empty,
    output:{schema:empty, render:()=>[image]},
    async execute(args) {
      if (used || Object.keys(args).length) throw Error('One request without arguments allowed')
      used = true
      return {}
    }
  })
}

let definition
const dummy = {type:'image', attachment:{attachmentId:'test'}}
registerImageRequest({tools:{register:t=>{definition=t}}}, dummy)
await assert.rejects(definition.execute({path:'invalid'}))
assert.deepEqual(definition.output.render({}, await definition.execute({})), [dummy])
await assert.rejects(definition.execute({}))

const root = path.join(process.env.LOCALAPPDATA,'SeneschalVision121')
const lib = path.join(process.env.USERPROFILE,'.dsh/profiles/seneschal-vision121/node_modules/@local/codex-dsh-bridge/lib')
const file = path.join(lib,'dsh-executor.js')
const cfg = path.join(lib,'../../../..','cordis.patch.yml')
const backup = path.join(root,'before-request')
assert(fs.existsSync(path.join(root,'stop.request')))
if (process.argv[2] === 'restore') {
  for (const dest of [file,cfg]) fs.copyFileSync(path.join(backup,path.basename(dest)),dest)
  process.exit(0)
}
assert.equal(process.argv[2],'prepare')
let js = fs.readFileSync(file,'utf8')
function replace(before,after) {
  assert(js.includes(before),before)
  js=js.replace(before,()=>after)
}
replace('One explicitly selected image is attached directly to this message','One image can be obtained via request_image')
replace('Answer directly. No tools, files or reports.', 'Only request_image is available. No filesystem, OCR or other tools.')
replace('async function composeAgentSetup(ctx)', 'async function composeAgentSetup(ctx, image)')
replace('await presets.mount(agentCtx, agentPreset)', 'await presets.mount(agentCtx, agentPreset)\n      registerImageRequest(agentCtx, image)')
replace('async function createJobAgent(ctx, runtime, workingDirectory)', 'async function createJobAgent(ctx, runtime, workingDirectory, image)')
replace('await composeAgentSetup(ctx)', 'await composeAgentSetup(ctx, image)')
replace('await createJobAgent(ctx, runtime, workingDirectory)', 'await createJobAgent(ctx, runtime, workingDirectory, visionPrepared?.[1])')
replace("if (agent.ctx.tools.getAll(agent).length !== 0) throw new Error('Test requires an empty tool registry')",
  "if (agent.ctx.tools.getAll(agent).map(t=>t.name).join() !== 'request_image') throw Error('Unexpected tool set')")
replace("content: visionPrepared || [{ type: 'text', text: buildTaskPrompt(runtime, workingDirectory) }]",'content: [visionPrepared[0]]')
const yaml = fs.readFileSync(cfg,'utf8')
assert(yaml.includes('allow: []'))
fs.mkdirSync(backup)
for (const src of [file,cfg]) fs.copyFileSync(src,path.join(backup,path.basename(src)))
fs.writeFileSync(file,js+'\n'+registerImageRequest.toString()+'\n')
fs.writeFileSync(cfg,yaml.replace('allow: []','allow: [request_image]'))
