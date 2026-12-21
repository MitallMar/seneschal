import fs from 'node:fs'
import path from 'node:path'
import { createHash } from 'node:crypto'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

export const HERE = path.dirname(path.dirname(fileURLToPath(import.meta.url)))
export const TMP_ROOT = path.join(HERE, 'tmp')
export const FIXTURE_DIR = path.join(HERE, 'fixtures')
export const PNG = fs.readFileSync(path.join(FIXTURE_DIR, 'vision-png.png'))
export const JPEG = fs.readFileSync(path.join(FIXTURE_DIR, 'vision-jpeg.jpg'))
export const ORIGINAL_SENTINEL = 'ORIGINAL_PATH_SENTINEL_NEVER_READ'
export const BASE64_PREFIX = PNG.toString('base64').slice(0, 80)

fs.mkdirSync(TMP_ROOT, { recursive: true })

export function sha256(buffer) {
  return createHash('sha256').update(buffer).digest('hex')
}

export function newTemp(label) {
  return fs.mkdtempSync(path.join(TMP_ROOT, `${label.replace(/[^a-z0-9_-]/gi, '_')}-`))
}

export function jsonString(value) {
  return typeof value === 'string' ? value : JSON.stringify(value)
}

export function assertNoForbidden(label, value, forbidden, assert) {
  const text = jsonString(value)
  for (const needle of forbidden) {
    if (!needle) continue
    assert.equal(text.includes(needle), false, `${label} leaked a forbidden selected-image value`)
  }
}

/**
 * Decode with Pillow, not just magic bytes. The old fixture passed a weak SOI/
 * EOI double yet fails this real decoder. Kept synchronous so every admission
 * callback can use the same test-environment oracle.
 */
export function pillowCanDecode(buffer) {
  const probeDir = fs.mkdtempSync(path.join(TMP_ROOT, 'pillow-'))
  const inputPath = path.join(probeDir, 'input.bin')
  const outputPath = path.join(probeDir, 'output.json')
  try {
    fs.writeFileSync(inputPath, buffer)
    const run = spawnSync('python', ['-B', path.join(HERE, 'pillow_probe.py'), inputPath, outputPath], {
      stdio: 'ignore',
      windowsHide: true,
      timeout: 30000,
    })
    if (run.error) return { ok: false, error: `spawn: ${run.error.code || run.error.message}` }
    if (!fs.existsSync(outputPath)) return { ok: false, error: `Pillow probe produced no result (status ${run.status})` }
    const result = JSON.parse(fs.readFileSync(outputPath, 'utf8'))
    return result
  } finally {
    fs.rmSync(probeDir, { recursive: true, force: true })
  }
}

function addOrder(capture, name) {
  capture.order.push(name)
}

/**
 * Build a direct runDshJob runtime over an allowlisted staged copy.
 * The attachment double validates real decoded bytes with Pillow and returns
 * an ImageAttachmentRef-shaped object. This is an offline double, not DSH SDK.
 */
export async function makeExecutorScenario(options = {}) {
  const { runDshJob } = await import('../../plugin/lib/dsh-executor.js')
  const root = newTemp(options.label || 'executor')
  const jobDir = path.join(root, 'job')
  const inputDir = path.join(jobDir, 'input')
  fs.mkdirSync(inputDir, { recursive: true })

  const data = options.data ?? PNG
  const fileName = options.fileName ?? 'selected.png'
  const storedAs = options.storedAs ?? `input/001-${fileName}`
  const stagedPath = storedAs === '../escape.bin' ? path.join(jobDir, 'escape.bin') : path.join(jobDir, storedAs)
  if (options.writeActual !== false) {
    fs.mkdirSync(path.dirname(stagedPath), { recursive: true })
    fs.writeFileSync(stagedPath, data)
  }
  const originalPath = path.join(root, ORIGINAL_SENTINEL + '.png')
  const entry = {
    input_id: options.inputId ?? 'in-001',
    original_path: originalPath,
    stored_as: storedAs,
    bytes: options.bytes ?? data.length,
    sha256: options.sha ?? sha256(data),
  }
  const inputs = options.inputs ?? [entry]
  const request = {
    executor: 'dsh',
    task: options.task ?? 'Offline bridge vision integration test. Return the captured first-message blocks.',
    input_files: inputs,
    constraints: { max_steps: 10, timeout_seconds: 120, max_output_tokens: 1024 },
  }
  if (options.vision !== undefined) request.vision = options.vision
  else if (options.defaultVision) request.vision = { mode: 'single_image', input_id: entry.input_id }
  const explicitVisionValue = options.vision !== undefined && options.vision !== null && options.vision !== false
  if ((options.defaultVision || explicitVisionValue) && options.protocol !== 'omit') {
    request.vision_protocol = options.protocol ?? 1
  } else if (options.protocol !== undefined && options.protocol !== 'omit') {
    request.vision_protocol = options.protocol
  }
  if (options.executor !== undefined) request.executor = options.executor

  const capture = {
    creates: 0,
    createArgs: [],
    followups: [],
    admittedCalls: 0,
    admittedParts: [],
    decodedBytes: [],
    logs: [],
    disposed: 0,
    order: [],
    resolveCalls: 0,
  }

  let attachmentService
  if (options.attachmentsMode === 'missing') {
    attachmentService = undefined
  } else if (options.attachmentsMode === 'no-method') {
    attachmentService = { saveImages: async () => [] }
  } else {
    attachmentService = {
      async admitPromptContent(parts) {
        capture.admittedCalls += 1
        addOrder(capture, 'admitPromptContent')
        capture.admittedParts.push(parts)
        if (options.attachmentsMode === 'throw') {
          const error = new Error(`synthetic validator rejected: ${parts?.[1]?.data}`)
          error.code = 'ATTACHMENT_BAD_IMAGE'
          throw error
        }
        if (options.attachmentsMode === 'malformed') return [parts[0]]
        if (options.attachmentsMode === 'wrong-order') {
          return [
            { type: 'image', attachment: { attachmentId: 'ref-wrong-order' } },
            parts[0],
          ]
        }
        if (options.attachmentsMode === 'changed-text') {
          return [parts[0], { type: 'text', text: 'changed by service' }]
        }
        if (Array.isArray(parts) && parts.length === 2 && parts[1]?.type === 'image') {
          const decoded = Buffer.from(parts[1].data, 'base64')
          capture.decodedBytes.push(decoded)
          const decodedCheck = pillowCanDecode(decoded)
          if (!decodedCheck.ok && !options.allowUndecodableAdmission) {
            const error = new Error(`synthetic Pillow rejected: ${parts[1].data}`)
            error.code = 'ATTACHMENT_INVALID_IMAGE'
            throw error
          }
        }
        if (options.attachmentsMode === 'no-attachment-id') {
          return [parts[0], { type: 'image', attachment: { mediaType: parts[1].mediaType } }]
        }
        if (options.attachmentsMode === 'empty-attachment-id') {
          return [parts[0], { type: 'image', attachment: { attachmentId: '   ' } }]
        }
        if (options.attachmentsMode === 'extra-image') {
          return [
            parts[0],
            { type: 'image', attachment: { attachmentId: 'ref-a' } },
            { type: 'image', attachment: { attachmentId: 'ref-b' } },
          ]
        }
        return [
          { type: 'text', text: parts[0].text },
          {
            type: 'image',
            attachment: {
              attachmentId: options.attachmentId ?? 'offline-double-ref-1',
              mediaType: parts[1].mediaType,
              bytes: decodedLength(parts),
            },
          },
        ]
      },
    }
  }

  const selection = options.selection ?? { provider: 'offline-test', model: 'offline-vision-model', reasoningEffort: null }
  const agent = {
    session: {
      seq: 0,
      events: [],
      append() {},
      snapshotEvents(from) { return this.events.filter((event) => event.seq >= from) },
    },
    status: 'idle',
    followup(message) {
      addOrder(capture, 'followup')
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
    async create(args) {
      capture.creates += 1
      addOrder(capture, 'create')
      capture.createArgs.push(args)
      return handle
    },
  }

  const llm = options.llmMode === 'missing'
    ? undefined
    : options.llmMode === 'no-resolver'
      ? {}
      : {
          async resolveModel(provider, model) {
            capture.resolveCalls += 1
            addOrder(capture, 'resolveModel')
            if (options.resolveThrows) {
              const error = new Error(`resolver failure ${ORIGINAL_SENTINEL} ${PNG.toString('base64')}`)
              error.code = 'RESOLVER_BROKEN'
              throw error
            }
            if (options.llmMode === 'unknown') return { provider, id: model }
            if (options.llmMode === 'bad-modalities') return { provider, id: model, inputModalities: 'image' }
            if (options.llmMode === 'empty-modalities') return { provider, id: model, inputModalities: [] }
            return options.llmModel ?? { provider, id: model, inputModalities: ['text', 'image'] }
          },
        }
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
    enterWaiting() {},
    leaveWaiting() {},
    log(level, message) { capture.logs.push(`${level}: ${message}`) },
  }

  const result = await runDshJob(runtime)
  return { result, capture, request, jobDir, entry, originalPath, data, root, path: stagedPath }
}

function decodedLength(parts) {
  try {
    return Buffer.from(parts[1].data, 'base64').length
  } catch {
    return null
  }
}

export function captureDecoded(r, assert) {
  assert.equal(r.capture.decodedBytes.length, 1)
  return r.capture.decodedBytes[0]
}

export async function runTests(testCases, resultsFile) {
  const results = []
  for (const [name, fn] of testCases) {
    try {
      const details = await fn()
      results.push({ name, status: 'passed', details: details || 'ok' })
      process.stdout.write(`PASS ${name}\n`)
    } catch (error) {
      const message = error && error.message ? error.message : String(error)
      results.push({ name, status: 'failed', details: message.slice(0, 1200) })
      process.stdout.write(`FAIL ${name}: ${message}\n`)
    }
  }
  const passed = results.filter((item) => item.status === 'passed').length
  const failed = results.length - passed
  fs.mkdirSync(path.dirname(resultsFile), { recursive: true })
  fs.writeFileSync(resultsFile, JSON.stringify({ total: results.length, passed, failed, tests: results }, null, 2) + '\n', 'utf8')
  process.stdout.write(`SUMMARY ${path.basename(resultsFile)} total=${results.length} passed=${passed} failed=${failed}\n`)
  if (failed > 0) process.exitCode = 1
  return { results, passed, failed }
}
