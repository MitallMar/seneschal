// Emit only accounting fields. Never forward messages, tool data or session titles.
const fs = require('node:fs')
const {zstdDecompressSync} = require('node:zlib')
const lines = zstdDecompressSync(fs.readFileSync(process.argv[2]),
  {maxOutputLength: 256 * 1024 * 1024}).toString().trim().split('\n')
let provider, model
for (const line of lines) {
  const {type, time, data: d} = JSON.parse(line)
  if (type === 'request/context') {
    provider = d.provider
    model = d.model
  }
  if (!['turn/start','turn/end','assistant/message','step/end'].includes(type)) continue
  const u = d.usage
  const usage = u && {inputTokens:u.inputTokens, cacheReadTokens:u.cacheReadTokens,
    outputTokens:u.outputTokens, totalTokens:u.totalTokens}
  console.log(JSON.stringify({type,time,turn:d.turn,step:d.step,provider,model,
    completed:d.reason?.kind === 'completed',usage}))
}
