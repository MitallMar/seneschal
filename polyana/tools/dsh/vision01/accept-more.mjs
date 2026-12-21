import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { createHash, randomUUID } from 'node:crypto'
import { fileURLToPath } from 'node:url'
import { runDshJob } from '../candidate/lib/dsh-executor.js'
import { MAX_IMAGE_BYTES, selectVisionInput } from '../candidate/lib/vision.js'

const here = path.dirname(fileURLToPath(import.meta.url))
const tmpRoot = fs.mkdtempSync(path.join(here, 'tmp-vision-'))
const PNG = fs.readFileSync(path.join(here, 'fixtures', 'pixel.png'))
const JPEG = fs.readFileSync(path.join(here, 'fixtures', 'pixel.jpg'))
const MARKED_PNG = fs.readFileSync(path.join(here, 'fixtures', 'marked.png'))
const PNG_MAGIC = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])
const SENTINEL = 'SENTINEL_IMAGE_PAYLOAD_DO_NOT_LEAK'
const ORIGINAL_SENTINEL = 'ORIGINAL_PATH_SENTINEL_NEVER_READ'

fs.mkdirSync(tmpRoot, { recursive: true })

function sha256(buffer) {
  return createHash('sha256').update(buffer).digest('hex')
}

const results = []

async function test(name, fn) {
  try {
    const details = await fn()
    results.push({ name, status: 'passed', details: details || 'ok' })
    process.stdout.write(`PASS ${name}\n`)
  } catch (error) {
    const message = error && error.message ? error.message : String(error)
    results.push({ name, status: 'failed', details: message.slice(0, 800) })
    process.stdout.write(`FAIL ${name}: ${message}\n`)
  }
}

function assertNoLeak(label, value, forbidden) {
  const text = typeof value === 'string' ? value : JSON.stringify(value)
  for (const needle of forbidden) {
    assert.equal(text.includes(needle), false, `${label} must not contain a forbidden image/original-path value`)
  }
}

async function scenario(name, options = {}) {
  const root = fs.mkdtempSync(path.join(tmpRoot, `${name.replace(/[^a-z0-9_-]/gi, '_')}-`))
  const jobDir = path.join(root, 'job')
  const inputDir = path.join(jobDir, 'input')
  fs.mkdirSync(inputDir, { recursive: true })

  const data = options.data ?? PNG
  const fileName = options.fileName ?? 'selected.bin'
  const storedAs = options.storedAs ?? `input/${fileName}`
  const stagedPath = storedAs === '../escape.bin' ? path.join(jobDir, 'escape.bin') : path.join(jobDir, storedAs)
  if (options.writeActual !== false) {
    fs.mkdirSync(path.dirname(stagedPath), { recursive: true })
    fs.writeFileSync(stagedPath, data)
  }
  const originalPath = path.join(root, ORIGINAL_SENTINEL + '.png')
  const entry = {
    input_id: options.inputId ?? 'photo',
    original_path: originalPath,
    stored_as: storedAs,
    bytes: options.bytes ?? data.length,
    sha256: options.sha ?? sha256(data),
  }
  const inputs = options.inputs ?? [entry]
  const request = {
    task: 'Offline bridge vision integration test. Return the captured first-message blocks.',
    input_files: inputs,
    constraints: { max_steps: 10, timeout_seconds: 120, max_output_tokens: 1024 },
  }
  if (options.vision !== undefined) request.vision = options.vision
  else if (options.defaultVision) request.vision = { mode: 'single_image', input_id: entry.input_id }

  const capture = {
    creates: 0,
    followups: [],
    admittedCalls: 0,
    admittedParts: [],
    decodedBytes: [],
    logs: [],
    disposed: 0,
  }

  const attachmentService = options.attachmentsMode === 'missing'
    ? undefined
    : options.attachmentsMode === 'no-method'
      ? { saveImages: async () => [] }
      : {
          async admitPromptContent(parts) {
            capture.admittedCalls += 1
            capture.admittedParts.push(parts)
            if (options.attachmentsMode === 'throw') {
              const error = new Error(`synthetic validator rejected: ${parts?.[1]?.data}`)
              error.code = 'ATTACHMENT_BAD_IMAGE'
              throw error
            }
            if (options.attachmentsMode === 'malformed') return [parts[0]]
            assert.equal(Array.isArray(parts), true)
            assert.equal(parts.length, 2)
            assert.equal(parts[0].type, 'text')
            assert.equal(typeof parts[0].text, 'string')
            assert.equal(parts[1].type, 'image')
            assert.equal(typeof parts[1].data, 'string')
            assert.match(parts[1].mediaType, /^image\/(png|jpeg)$/)
            const decoded = Buffer.from(parts[1].data, 'base64')
            capture.decodedBytes.push(decoded)
            const valid = parts[1].mediaType === 'image/png'
              ? decoded.subarray(0, 8).equals(PNG_MAGIC) && decoded.includes(Buffer.from('IEND'))
              : decoded.length > 4 && decoded[0] === 0xff && decoded[1] === 0xd8 && decoded[decoded.length - 2] === 0xff && decoded[decoded.length - 1] === 0xd9
            if (!valid) {
              const error = new Error(`synthetic validator rejected: ${parts[1].data}`)
              error.code = 'ATTACHMENT_INVALID_IMAGE'
              throw error
            }
            return [
              { type: 'text', text: parts[0].text },
              { type: 'image', attachment: { attachmentId: 'offline-double-ref-1', mediaType: parts[1].mediaType, bytes: decoded.length } },
            ]
          },
        }

  const selection = { provider: 'offline-test', model: 'offline-vision-model', reasoningEffort: null }
  const agent = {
    session: {
      seq: 0,
      events: [],
      append() {},
      snapshotEvents(from) { return this.events.filter((event) => event.seq >= from) },
    },
    status: 'idle',
    followup(message) {
      capture.followups.push(message)
      const start = this.session.seq
      this.session.events = [
        { seq: start + 1, type: 'turn/start', data: {} },
        { seq: start + 2, type: 'assistant/message', data: { message: { role: 'assistant', content: [{ type: 'text', text: 'OFFLINE_FOLLOWUP_CAPTURED' }] } } },
        { seq: start + 3, type: 'turn/end', data: { reason: { kind: 'completed' } } },
      ]
      this.session.seq = start + 3
    },
    async whenIdle() {},
    cancel() {},
  }
  const handle = { agent, async dispose() { capture.disposed += 1 } }
  const agents = {
    async create() { capture.creates += 1; return handle },
  }
  const llm = options.llmModel ? { async resolveModel() { return options.llmModel } } : undefined
  const attachmentsProperty = options.attachmentsViaProperty ? attachmentService : undefined
  const ctx = {
    attachments: attachmentsProperty,
    get(service) {
      if (service === 'agents') return agents
      if (service === 'agentDefaultModel') return { currentSelection: () => selection }
      if (service === 'permissionPresets') return { set() {}, current: () => 'workspace-write' }
      if (service === 'approval') return { overrideOf: () => 'never' }
      if (service === 'sandboxPolicy') return { resolve: () => ({ mode: 'workspace-write', workspaceRoot: jobDir }) }
      if (service === 'workingDirectory') return { get: () => jobDir }
      if (service === 'sessions') return { async flush() {} }
      if (service === 'attachments') return options.attachmentsViaProperty ? undefined : attachmentService
      if (service === 'llm') return llm
      return undefined
    },
    on() { return () => {} },
  }
  const abortController = new AbortController()
  const runtime = {
    request,
    ctx,
    resultDir: jobDir,
    jobId: 'offline-test-job',
    store: { jobPaths: () => ({ dir: jobDir }) },
    signal: abortController.signal,
    state: {},
    setExecutorInfo() {},
    setSessionId() {},
    setAction() {},
    setProgress() {},
    markLimitApplied() {},
    getAppliedLimits: () => ({}),
    getAbortReason: () => null,
    abortJob() {},
    log(level, message) { capture.logs.push(`${level}: ${message}`) },
  }

  const result = await runDshJob(runtime)
  return { result, capture, request, jobDir, entry, originalPath, data }
}

await test('legacy_without_vision_does_not_touch_attachments', async () => {
  const r = await scenario('legacy', { attachmentsMode: 'missing' })
  assert.equal(r.result.kind, 'succeeded')
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.creates, 1)
  assert.equal(r.capture.followups.length, 1)
  assert.equal(r.capture.followups[0].content.length, 1)
  assert.equal(r.capture.followups[0].content[0].type, 'text')
  assert.match(r.capture.followups[0].content[0].text, /=== TASK ===/)
  assert.equal(r.capture.disposed, 1)
  return 'one text block; zero attachment calls'
})

await test('explicit_false_vision_is_text_only', async () => {
  const r = await scenario('vision_false', { attachmentsMode: 'missing', vision: false })
  assert.equal(r.result.kind, 'succeeded')
  assert.equal(r.capture.followups[0].content.length, 1)
  assert.equal(r.capture.followups[0].content[0].type, 'text')
  assert.equal(r.capture.admittedCalls, 0)
  return 'explicit false keeps legacy path'
})

await test('png_explicit_selection_uses_one_followup_and_preserves_bytes', async () => {
  const r = await scenario('png_ok', { data: PNG, defaultVision: true })
  assert.equal(r.result.kind, 'succeeded')
  assert.equal(r.capture.creates, 1)
  assert.equal(r.capture.admittedCalls, 1)
  assert.equal(r.capture.followups.length, 1)
  assert.equal(r.capture.admittedParts[0][1].mediaType, 'image/png')
  const content = r.capture.followups[0].content
  assert.deepEqual(content.map((part) => part.type), ['text', 'image'])
  assert.equal(content[1].type, 'image')
  assert.equal(typeof content[1].attachment, 'object')
  assert.equal('image_url' in content[1], false)
  assert.equal(captureDecoded(r).equals(r.data), true)
  assert.equal(r.capture.followups[0].role, 'user')
  assert.equal(r.capture.disposed, 1)
  assertNoLeak('prompt', content[0].text, [r.data.toString('base64'), r.originalPath, ORIGINAL_SENTINEL])
  assertNoLeak('result', r.result, [r.data.toString('base64'), r.originalPath, ORIGINAL_SENTINEL])
  assertNoLeak('logs', r.capture.logs, [r.data.toString('base64'), r.originalPath, ORIGINAL_SENTINEL])
  return 'one [text,image] followup; decoded admission equals staged fixture'
})

await test('jpeg_explicit_selection_uses_one_followup_and_preserves_bytes', async () => {
  const r = await scenario('jpeg_ok', { data: JPEG, defaultVision: true })
  assert.equal(r.result.kind, 'succeeded')
  assert.equal(r.capture.followups.length, 1)
  assert.deepEqual(r.capture.followups[0].content.map((part) => part.type), ['text', 'image'])
  assert.equal(r.capture.admittedParts[0][1].mediaType, 'image/jpeg')
  assert.equal(captureDecoded(r).equals(JPEG), true)
  assert.equal(r.capture.followups[0].content[1].type, 'image')
  assert.equal('image_url' in r.capture.followups[0].content[1], false)
  assert.equal(r.capture.disposed, 1)
  return 'JPEG magic accepted; one [text,image] followup'
})

await test('image_marker_is_not_echoed_to_prompt_result_or_logs', async () => {
  const r = await scenario('marked_ok', { data: MARKED_PNG, defaultVision: true })
  assert.equal(r.result.kind, 'succeeded')
  assert.deepEqual(captureDecoded(r), MARKED_PNG)
  const forbidden = [MARKED_PNG.toString('base64'), SENTINEL, ORIGINAL_SENTINEL, r.originalPath]
  assertNoLeak('prompt', r.capture.followups[0].content[0].text, forbidden)
  assertNoLeak('result', r.result, forbidden)
  assertNoLeak('logs', r.capture.logs, forbidden)
  return 'sentinel payload and base64 absent from prompt/result/runtime logs'
})

await test('missing_attachment_service_fails_before_agent_or_followup', async () => {
  const r = await scenario('missing_service', { defaultVision: true, attachmentsMode: 'missing' })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_SERVICE_UNAVAILABLE')
  assert.equal(r.result.usageRaw, null)
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.followups.length, 0)
  assertNoLeak('error', r.result, [r.data.toString('base64'), r.originalPath, ORIGINAL_SENTINEL])
  return 'VISION_SERVICE_UNAVAILABLE; zero agents and zero followups'
})

await test('attachment_service_without_admission_method_is_unavailable', async () => {
  const r = await scenario('no_method', { defaultVision: true, attachmentsMode: 'no-method' })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_SERVICE_UNAVAILABLE')
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.followups.length, 0)
  return 'method contract checked before provider submission'
})

await test('unknown_or_unselected_input_id_is_rejected_before_agent', async () => {
  const r = await scenario('unknown_id', { defaultVision: true, vision: { mode: 'single_image', input_id: 'not-there' } })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_INPUT_NOT_FOUND')
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.followups.length, 0)
  return 'unsubmitted id cannot select a file'
})

await test('vision_request_with_extra_or_missing_fields_is_not_sniffed', async () => {
  const extra = await scenario('extra_fields', { defaultVision: true, vision: { mode: 'single_image', input_id: 'photo', path: 'C:\\outside.png' } })
  assert.equal(extra.result.errors[0].code, 'VISION_REQUEST_INVALID')
  assert.equal(extra.capture.creates, 0)
  const mode = await scenario('bad_mode', { defaultVision: true, vision: { mode: 'auto', input_id: 'photo' } })
  assert.equal(mode.result.errors[0].code, 'VISION_MODE_UNSUPPORTED')
  assert.equal(mode.capture.creates, 0)
  return 'strict explicit protocol; no path or task-text inference'
})

await test('stored_path_escape_is_rejected_before_agent', async () => {
  const r = await scenario('escape', { defaultVision: true, storedAs: '../escape.bin' })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_INPUT_PATH_ESCAPE')
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.followups.length, 0)
  return 'stored_as outside <job>/input rejected'
})

await test('changed_sha256_in_staged_input_is_rejected_before_agent', async () => {
  const changed = Buffer.from(PNG)
  changed[changed.length - 1] ^= 0x01
  const r = await scenario('tampered_hash', { defaultVision: true, data: changed, sha: sha256(PNG) })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'INPUT_INTEGRITY_FAILED')
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.followups.length, 0)
  assertNoLeak('error', r.result, [PNG.toString('base64'), changed.toString('base64'), r.originalPath, ORIGINAL_SENTINEL])
  return 'integrity preflight rejects a same-size content change'
})

await test('changed_size_in_staged_input_is_rejected_before_agent', async () => {
  const r = await scenario('tampered_size', { defaultVision: true, data: Buffer.concat([PNG, Buffer.from('x')]), bytes: PNG.length, sha: sha256(Buffer.concat([PNG, Buffer.from('x')])) })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'INPUT_INTEGRITY_FAILED')
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.followups.length, 0)
  return 'integrity preflight rejects a size change'
})

await test('oversized_image_is_rejected_before_agent_or_attachment', async () => {
  const r = await scenario('too_large', {
    defaultVision: true,
    data: Buffer.from('not-read-because-size-precheck-wins'),
    bytes: MAX_IMAGE_BYTES + 1,
    sha: '0'.repeat(64),
  })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_IMAGE_TOO_LARGE')
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.followups.length, 0)
  return `metadata > ${MAX_IMAGE_BYTES} bytes rejected before admission`
})

await test('non_png_jpeg_input_is_rejected_before_service_or_agent', async () => {
  const gif = Buffer.from('GIF89a-not-supported')
  const r = await scenario('unsupported_type', { defaultVision: true, data: gif })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_IMAGE_TYPE_UNSUPPORTED')
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.followups.length, 0)
  assertNoLeak('error', r.result, [gif.toString('base64'), r.originalPath, ORIGINAL_SENTINEL])
  return 'GIF-like bytes rejected by magic-byte policy'
})

await test('corrupt_png_is_rejected_once_by_service_without_followup_or_leak', async () => {
  const corrupt = Buffer.concat([PNG_MAGIC, Buffer.from('this is not a complete png')])
  const r = await scenario('corrupt_png', { defaultVision: true, data: corrupt })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_ATTACHMENT_REJECTED')
  assert.match(r.result.errors[0].message, /ATTACHMENT_INVALID_IMAGE/)
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.admittedCalls, 1, 'exactly one admission attempt, no retry')
  assert.equal(r.capture.followups.length, 0)
  assert.equal(r.capture.disposed, 0)
  assertNoLeak('error', r.result, [corrupt.toString('base64'), r.originalPath, ORIGINAL_SENTINEL])
  return 'one rejected admission; no retry, no fallback, no agent creation'
})

await test('throwing_attachment_service_cannot_echo_base64_into_error_or_logs', async () => {
  const r = await scenario('service_throws', { defaultVision: true, attachmentsMode: 'throw' })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_ATTACHMENT_REJECTED')
  assert.match(r.result.errors[0].message, /ATTACHMENT_BAD_IMAGE/)
  assert.equal(r.capture.admittedCalls, 1)
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.followups.length, 0)
  assertNoLeak('error', r.result, [PNG.toString('base64'), r.originalPath, ORIGINAL_SENTINEL])
  assertNoLeak('logs', r.capture.logs, [PNG.toString('base64'), r.originalPath, ORIGINAL_SENTINEL])
  return 'bounded sanitized diagnostic only; no raw exception message'
})

await test('malformed_admission_result_is_rejected_before_agent', async () => {
  const r = await scenario('bad_admission_result', { defaultVision: true, attachmentsMode: 'malformed' })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_ATTACHMENT_RESPONSE_INVALID')
  assert.equal(r.capture.admittedCalls, 1)
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.followups.length, 0)
  return 'returned content must be exactly one text and one attachment block'
})

await test('explicit_text_only_model_metadata_is_rejected_before_agent', async () => {
  const r = await scenario('text_only_model', { defaultVision: true, llmModel: { inputModalities: ['text'] } })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_MODEL_UNSUPPORTED')
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.followups.length, 0)
  return 'explicit text-only capability rejected before any attachment or provider call'
})

await test('attachments_property_fallback_is_supported', async () => {
  const r = await scenario('property_fallback', { defaultVision: true, attachmentsViaProperty: true })
  assert.equal(r.result.kind, 'succeeded')
  assert.equal(r.capture.admittedCalls, 1)
  assert.equal(r.capture.followups.length, 1)
  assert.deepEqual(r.capture.followups[0].content.map((part) => part.type), ['text', 'image'])
  return 'ctx.attachments fallback reaches one admitted followup'
})

await test('staged_image_without_explicit_vision_stays_text_only', async () => {
  const r = await scenario('text_only_mention', { attachmentsMode: 'missing' })
  assert.equal(r.result.kind, 'succeeded')
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.followups.length, 1)
  assert.equal(r.capture.followups[0].content.length, 1)
  return 'input file exists but no explicit vision field => legacy text mode'
})

function captureDecoded(r) {
  assert.equal(r.capture.decodedBytes.length, 1)
  return r.capture.decodedBytes[0]
}


await test('real_project_jpeg_validated_by_pillow', async () => {
  const img = fs.readFileSync(process.argv[2])
  const r = await scenario('real_jpeg', {data:img, defaultVision:true, inputId:'in-001', fileName:'001-views.jpg', llmModel:{inputModalities:['image','text']}})
  assert.equal(r.result.kind,'succeeded')
  assert.equal(r.capture.followups.length,1)
  assert.deepEqual(r.capture.followups[0].content.map(p=>p.type),['text','image'])
  assert.deepEqual(captureDecoded(r),img)
  assertNoLeak('real JPEG', [r.result,r.capture.followups], [img.toString('base64')])
  return 'bytes match'
})
await test('stock_request_has_no_vision', async () => {
  const r=await scenario('stock', {data:JPEG,inputId:'in-001',fileName:'001-views.jpg'})
  assert.deepEqual(r.capture.followups[0].content.map(p=>p.type),['text'])
  return 'unchanged client never attaches pixels'
})
await test('unknown_capability_reaches_followup', async () => {
  const r=await scenario('missing_capability', {defaultVision:true,llmModel:{}})
  assert.equal(r.capture.followups.length,1)
  return 'unknown capability accepted'
})
fs.rmSync(tmpRoot, { recursive: true, force: true })
const passed = results.filter((item) => item.status === 'passed').length
const failed = results.length - passed
fs.writeFileSync(path.join(here, 'independent.json'), JSON.stringify({ total: results.length, passed, failed, tests: results }, null, 2) + '\n', 'utf8')
process.stdout.write(`SUMMARY total=${results.length} passed=${passed} failed=${failed}\n`)
if (failed > 0) process.exitCode = 1
