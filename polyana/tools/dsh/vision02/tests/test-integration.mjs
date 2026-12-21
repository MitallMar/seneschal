import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  TMP_ROOT,
  PNG,
  JPEG,
  ORIGINAL_SENTINEL,
  sha256,
  assertNoForbidden,
  newTemp,
  pillowCanDecode,
  runTests,
} from './helpers/vision-harness.mjs'
import {
  VERSION,
  invokeClient,
  invokeClientCli,
  writeHealth,
  supportedVisionCapability,
  listJobs,
  readJob,
  waitForTerminal,
} from './helpers/client-harness.mjs'
import { makeWorker } from './helpers/worker-harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const tests = []
const test = (name, fn) => tests.push([name, fn])

test('real_client_entrypoint_reports_version_and_help_capability', async () => {
  const version = invokeClientCli(['version'])
  assert.equal(version.status, 0, `${version.stdout} ${version.stderr}`)
  assert.equal(version.json.ok, true)
  assert.equal(version.json.version, VERSION)
  assert.equal(version.json.protocol, 1)
  const help = invokeClientCli(['help'])
  assert.equal(help.status, 0, `${help.stdout} ${help.stderr}`)
  assert.equal(help.json.ok, true)
  assert.match(help.json.usage.join('\n'), /-Vision \[-VisionInputId <input_id>\]/)
  return 'actual PS5.1 script entrypoint executes version/help; reports 1.2.1 and documents the explicit vision interface'
})

function sourceFixture(root, data, name = 'chosen-secret-name.png') {
  const sourceDir = path.join(root, `original-${ORIGINAL_SENTINEL}_NEVER_READ`)
  fs.mkdirSync(sourceDir, { recursive: true })
  const sourcePath = path.join(sourceDir, name)
  fs.writeFileSync(sourcePath, data)
  return sourcePath
}

function assertFlowNoLeak(label, value, { sourcePath, stagedPath, data, inputId, includeBytes = false }) {
  const forbidden = [
    sourcePath,
    ORIGINAL_SENTINEL,
    stagedPath,
    path.basename(stagedPath),
    sha256(data),
    data.toString('base64'),
    inputId,
  ]
  if (includeBytes) forbidden.push(String(data.length))
  assertNoForbidden(label, value, forbidden, assert)
}

async function positiveFlow({ label, data, fileName, key, idempotency = false }) {
  const root = newTemp(label)
  const stateDir = path.join(root, 'state')
  const resultDir = path.join(root, 'result')
  const sourcePath = sourceFixture(root, data, fileName)
  const worker = await makeWorker()
  let stopped = false
  try {
    worker.setResultDir(resultDir)
    const health = worker.health
    assert.equal(health.version, VERSION)
    assert.equal(health.capabilities.vision.supported, true)
    assert.equal(health.capabilities.vision.protocol, 1)
    assert.deepEqual(health.capabilities.vision.modes, ['single_image'])
    assert.deepEqual(health.capabilities.vision.media_types, ['image/png', 'image/jpeg'])
    assert.equal(health.capabilities.vision.explicit_only, true)
    assert.equal(health.capabilities.vision.default_mode, 'text')
    assert.equal(health.capabilities.vision.requires_input_id, true)
    assert.equal(health.services.attachments, true)
    assert.equal(health.services.llm, true)

    const task = 'Report the printed control word from the attached image. Do not guess.'
    const submitted = invokeClient({
      stateDir: worker.stateDir,
      resultDir,
      key,
      task,
      inputFiles: [sourcePath],
      vision: true,
    })
    assert.equal(submitted.runError, null)
    assert.equal(submitted.status, 0, `client exit ${submitted.status}: ${submitted.stdout} ${submitted.stderr}`)
    assert.ok(submitted.json, `client JSON parse: ${submitted.parseError}; stderr=${submitted.stderr}`)
    assert.equal(submitted.json.ok, true)
    assert.equal(submitted.json.command, 'submit')
    assert.equal(submitted.json.repeated, false)
    assert.equal(submitted.json.executor, 'dsh')
    assert.match(submitted.json.job_id, /^job-[0-9a-f]{32}$/)
    assert.deepEqual(submitted.json.vision, { mode: 'single_image', input_id: 'in-001' })
    assert.equal(submitted.json.vision_protocol, 1)

    const jobId = submitted.json.job_id
    const jobDir = path.join(worker.stateDir, 'jobs', jobId)
    const request = JSON.parse(fs.readFileSync(path.join(jobDir, 'request.json'), 'utf8'))
    assert.deepEqual(request.vision, { mode: 'single_image', input_id: 'in-001' })
    assert.equal(request.vision_protocol, 1)
    assert.equal(request.executor, 'dsh')
    assert.equal(request.client_version, VERSION)
    assert.equal(request.task, task)
    assert.equal(request.input_files.length, 1)
    const entry = request.input_files[0]
    assert.equal(entry.input_id, submitted.json.vision.input_id)
    assert.equal(entry.original_path.toLowerCase(), sourcePath.toLowerCase())
    assert.equal(entry.bytes, data.length)
    assert.equal(entry.sha256, sha256(data))
    assert.match(entry.stored_as, /^input[\\/]001-/)
    assert.equal(path.isAbsolute(entry.stored_as), false)
    assert.equal(entry.stored_as.includes('..'), false)
    assert.match(request.fingerprint, /^[0-9a-f]{64}$/)
    assert.equal(submitted.json.fingerprint, request.fingerprint)
    const stagedPath = path.join(jobDir, entry.stored_as)
    assert.equal(fs.readFileSync(stagedPath).equals(data), true)

    const done = await waitForTerminal(worker.stateDir, jobId, 20000)
    assert.equal(done.result.state, 'succeeded', JSON.stringify(done.result.errors))
    assert.equal(done.result.errors.length, 0)
    assert.equal(done.result.executor.kind, 'dsh')
    assert.equal(done.result.answer.text, 'OFFLINE_WORKER_FOLLOWUP_CAPTURED')

    assert.equal(worker.capture.resolveCalls, 1)
    assert.equal(worker.capture.admittedCalls, 1)
    assert.equal(worker.capture.creates, 1)
    assert.equal(worker.capture.followups.length, 1, 'exactly one first-message followup')
    assert.equal(worker.capture.disposed, 1)
    assert.deepEqual(worker.capture.order, ['resolveModel', 'admitPromptContent', 'create', 'followup'])
    const followup = worker.capture.followups[0]
    assert.equal(followup.role, 'user')
    assert.deepEqual(followup.source, { kind: 'user' })
    assert.deepEqual(followup.content.map((part) => part.type), ['text', 'image'])
    assert.deepEqual(Object.keys(followup.content[1]).sort(), ['attachment', 'type'])
    assert.equal(followup.content[1].attachment.attachmentId, 'offline-double-ref-worker-1')
    assert.equal('data' in followup.content[1], false)
    assert.equal('image_url' in followup.content[1], false)
    assert.equal(worker.capture.decodedBytes.length, 1)
    assert.equal(worker.capture.decodedBytes[0].equals(data), true)
    assert.equal(pillowCanDecode(worker.capture.decodedBytes[0]).ok, true)
    assert.equal(worker.capture.admittedParts[0][1].mediaType, data === PNG ? 'image/png' : 'image/jpeg')

    assertFlowNoLeak('prompt', followup.content[0].text, { sourcePath, stagedPath, data, inputId: entry.input_id, includeBytes: true })
    assert.match(followup.content[0].text, /One explicitly selected image is attached directly to this message/)
    assert.equal(followup.content[0].text.includes('IMAGE_ONLY_SENTINEL_4D2A'), false)
    assert.equal(followup.content[0].text.includes('IMAGE_ONLY_SENTINEL_9E61'), false)

    const job = readJob(worker.stateDir, jobId)
    const logPath = path.join(worker.stateDir, 'bridge.log')
    const bridgeLog = fs.existsSync(logPath) ? fs.readFileSync(logPath, 'utf8') : ''
    for (const [name, value] of [
      ['result', job.result],
      ['state', job.state],
      ['events', job.events],
      ['bridge-log', bridgeLog],
    ]) {
      assertFlowNoLeak(name, value, { sourcePath, stagedPath, data, inputId: entry.input_id })
    }
    assert.equal(worker.capture.runtimeLogs.some((line) => line.includes(sourcePath)), false)

    if (idempotency) {
      const repeated = invokeClient({
        stateDir: worker.stateDir,
        resultDir,
        key,
        task,
        inputFiles: [sourcePath],
        vision: true,
      })
      assert.equal(repeated.status, 0, `${repeated.stdout} ${repeated.stderr}`)
      assert.equal(repeated.json.repeated, true)
      assert.equal(repeated.json.job_id, jobId)
      assert.deepEqual(repeated.json.vision, { mode: 'single_image', input_id: 'in-001' })
      assert.equal(repeated.json.vision_protocol, 1)
      assert.equal(listJobs(worker.stateDir).length, 1)

      const conflict = invokeClient({
        stateDir: worker.stateDir,
        resultDir,
        key,
        task,
        inputFiles: [sourcePath],
        vision: false,
      })
      assert.equal(conflict.status, 10, `${conflict.stdout} ${conflict.stderr}`)
      assert.equal(conflict.json.ok, false)
      assert.equal(conflict.json.error.code, 'REQUEST_KEY_CONFLICT')
      assert.equal(listJobs(worker.stateDir).length, 1)
      assert.equal(worker.capture.followups.length, 1)
      assert.equal(worker.capture.creates, 1)
      assert.equal(worker.capture.admittedCalls, 1)
    }
    return { worker, request, job, followup, capture: worker.capture, done, stateDir: worker.stateDir, resultDir }
  } finally {
    if (!stopped) {
      stopped = true
      await worker.stop()
    }
  }
}

test('powershell_client_to_worker_png_one_followup_order_bytes_idempotency_and_no_leaks', async () => {
  await positiveFlow({ label: 'main-png', data: PNG, fileName: 'chosen-secret-name.png', key: 'main-png-vision-key', idempotency: true })
  return 'actual PS5.1 client functions under an isolated driver wrote request.json+staged PNG (only sandbox-denied ACL setup shimmed); worker followed resolveModel -> admit(Pillow-valid bytes) -> create -> one followup [text,image]; repeat same job; text conflict rejected; no leaks'
})

test('powershell_client_to_worker_jpeg_preserves_bytes_and_order', async () => {
  await positiveFlow({ label: 'main-jpeg', data: JPEG, fileName: 'chosen-secret-name.jpg', key: 'main-jpeg-vision-key' })
  return 'actual PS5.1 client functions via isolated ACL-shimmed driver -> queue -> worker -> one ordered followup with Pillow-valid JPEG bytes preserved'
})

test('client_default_text_mode_ignores_image_filename_task_and_input_presence', async () => {
  const root = newTemp('client-text-default')
  const stateDir = path.join(root, 'state')
  const resultDir = path.join(root, 'result')
  writeHealth(stateDir)
  const source = sourceFixture(root, PNG, 'photo.png')
  const task = 'The task text mentions an attached photo.png but vision was not requested.'
  const submitted = invokeClient({ stateDir, resultDir, key: 'text-default-key', task, inputFiles: [source], vision: false })
  assert.equal(submitted.status, 0, `${submitted.stdout} ${submitted.stderr}`)
  assert.equal(submitted.json.ok, true)
  assert.equal('vision' in submitted.json, false)
  assert.equal('vision_protocol' in submitted.json, false)
  const job = readJob(stateDir, submitted.json.job_id)
  assert.equal(Object.prototype.hasOwnProperty.call(job.request, 'vision'), false)
  assert.equal(Object.prototype.hasOwnProperty.call(job.request, 'vision_protocol'), false)
  assert.equal(job.request.input_files.length, 1)
  assert.equal(job.request.task, task)
  return 'no -Vision => no request.vision, no vision_protocol; one ordinary input remains; filename/task text did not switch mode'
})

test('client_explicit_input_id_selects_one_of_two_inputs_and_changes_fingerprint', async () => {
  const root = newTemp('client-multi')
  const stateDir = path.join(root, 'state')
  const resultDir = path.join(root, 'result')
  writeHealth(stateDir)
  const dir = path.join(root, 'files')
  fs.mkdirSync(dir)
  const a = path.join(dir, 'a-first.png')
  const b = path.join(dir, 'b-second.jpg')
  fs.writeFileSync(a, PNG)
  fs.writeFileSync(b, JPEG)
  const task = 'Select the explicitly named staged input.'
  const first = invokeClient({ stateDir, resultDir, key: 'multi-key', task, inputFiles: [a, b], vision: true, visionInputId: 'in-002' })
  assert.equal(first.status, 0, `${first.stdout} ${first.stderr}`)
  assert.deepEqual(first.json.vision, { mode: 'single_image', input_id: 'in-002' })
  const job = readJob(stateDir, first.json.job_id)
  assert.deepEqual(job.request.vision, { mode: 'single_image', input_id: 'in-002' })
  assert.equal(job.request.vision_protocol, 1)
  assert.equal(job.request.input_files.length, 2)
  assert.equal(job.request.input_files[0].input_id, 'in-001')
  assert.equal(job.request.input_files[1].input_id, 'in-002')
  assert.equal(job.request.input_files[1].original_path.toLowerCase(), b.toLowerCase())
  assert.equal(job.request.input_files[1].sha256, sha256(JPEG))
  const selectedStage = path.join(job.jobDir, job.request.input_files[1].stored_as)
  assert.equal(fs.readFileSync(selectedStage).equals(JPEG), true)
  assert.equal(fs.readFileSync(path.join(job.jobDir, job.request.input_files[0].stored_as)).equals(PNG), true)

  const conflict = invokeClient({ stateDir, resultDir, key: 'multi-key', task, inputFiles: [a, b], vision: true, visionInputId: 'in-001' })
  assert.equal(conflict.status, 10, `${conflict.stdout} ${conflict.stderr}`)
  assert.equal(conflict.json.error.code, 'REQUEST_KEY_CONFLICT')
  assert.equal(listJobs(stateDir).length, 1)
  return 'in-002 maps to the second staged JPEG; same key with in-001 matches neither fingerprint nor staged bytes and is rejected without a second job'
})

test('client_requires_vision_to_name_exactly_one_staged_input', async () => {
  const root = newTemp('client-select-errors')
  const stateDir = path.join(root, 'state')
  writeHealth(stateDir)
  const dir = path.join(root, 'files')
  fs.mkdirSync(dir)
  const a = path.join(dir, 'a.png')
  const b = path.join(dir, 'b.png')
  fs.writeFileSync(a, PNG)
  fs.writeFileSync(b, PNG)
  const cases = [
    { args: { key: 'no-id', inputFiles: [a, b], vision: true }, code: 'VISION_INPUT_ID_REQUIRED' },
    { args: { key: 'no-input', inputFiles: [], vision: true }, code: 'VISION_INPUT_REQUIRED' },
    { args: { key: 'no-vision-switch', inputFiles: [a], vision: false, visionInputId: 'in-001' }, code: 'VISION_INPUT_ID_WITHOUT_VISION' },
    { args: { key: 'arbitrary-path', inputFiles: [a], vision: true, visionInputId: a }, code: 'VISION_INPUT_NOT_STAGED' },
    { args: { key: 'mock-run', inputFiles: [a], vision: true, executor: 'mock' }, code: 'VISION_EXECUTOR_UNSUPPORTED' },
  ]
  for (const item of cases) {
    const resultDir = path.join(root, 'results', item.args.key)
    const submitted = invokeClient({ stateDir, resultDir, task: 'Selection must be explicit.', ...item.args })
    assert.equal(submitted.status, 2, `${item.code}: ${submitted.stdout} ${submitted.stderr}`)
    assert.equal(submitted.json.ok, false)
    assert.equal(submitted.json.error.code, item.code)
  }
  assert.equal(listJobs(stateDir).length, 0)
  return 'two inputs without id, no input, VisionInputId without -Vision, path as id, and mock executor all fail before staging a job'
})

test('client_refuses_old_or_incompatible_worker_capability_announcement', async () => {
  const root = newTemp('client-cap-refusal')
  const dir = path.join(root, 'files')
  fs.mkdirSync(dir)
  const a = path.join(dir, 'a.png')
  fs.writeFileSync(a, PNG)
  const variants = [
    ['missing-capability', null],
    ['protocol-2', supportedVisionCapability({ protocol: 2 })],
    ['not-explicit', supportedVisionCapability({ explicit_only: false })],
    ['png-only', supportedVisionCapability({ media_types: ['image/png'] })],
  ]
  for (const [name, capability] of variants) {
    const stateDir = path.join(root, `state-${name}`)
    writeHealth(stateDir, { version: name === 'missing-capability' ? '1.2.0' : VERSION, vision: capability })
    const submitted = invokeClient({ stateDir, resultDir: path.join(root, `result-${name}`), key: `cap-${name}`, task: 'Try explicit vision.', inputFiles: [a], vision: true })
    assert.equal(submitted.status, 2, `${name}: ${submitted.stdout} ${submitted.stderr}`)
    assert.equal(submitted.json.ok, false)
    assert.equal(submitted.json.error.code, 'VISION_UNSUPPORTED')
    assert.equal(listJobs(stateDir).length, 0)
  }
  return 'missing capabilities, protocol 2, non-explicit mode, or missing PNG/JPEG declaration are refused before a job is written'
})

test('worker_rejects_tampered_vision_protocol_without_agent_or_followup', async () => {
  const root = newTemp('worker-protocol')
  const stateDir = path.join(root, 'state')
  const resultDir = path.join(root, 'result')
  writeHealth(stateDir)
  const source = sourceFixture(root, PNG)
  const submitted = invokeClient({ stateDir, resultDir, key: 'worker-protocol-key', task: 'Protocol mismatch check.', inputFiles: [source], vision: true })
  assert.equal(submitted.status, 0, `${submitted.stdout} ${submitted.stderr}`)
  const jobDir = path.join(stateDir, 'jobs', submitted.json.job_id)
  const requestPath = path.join(jobDir, 'request.json')
  const request = JSON.parse(fs.readFileSync(requestPath, 'utf8'))
  request.vision_protocol = 2
  fs.writeFileSync(requestPath, JSON.stringify(request), 'utf8')
  const worker = await makeWorker({ stateDir })
  try {
    const done = await waitForTerminal(stateDir, submitted.json.job_id, 15000)
    assert.equal(done.result.state, 'error')
    assert.equal(done.result.errors[0].code, 'VISION_PROTOCOL_UNSUPPORTED')
    assert.equal(worker.capture.resolveCalls, 0)
    assert.equal(worker.capture.admittedCalls, 0)
    assert.equal(worker.capture.creates, 0)
    assert.equal(worker.capture.followups.length, 0)
    assert.equal(done.result.errors[0].message.includes(source), false)
    assert.equal(done.result.errors[0].message.includes(sha256(PNG)), false)
  } finally {
    await worker.stop()
  }
  return 'worker rejected vision_protocol 2 before integrity/attachment/agent; zero followups; error has no image metadata'
})

test('worker_rejects_unknown_model_capability_before_attachment_and_followup', async () => {
  const root = newTemp('worker-unknown-model')
  const resultDir = path.join(root, 'result')
  const source = sourceFixture(root, PNG)
  const worker = await makeWorker({ llmMode: 'unknown' })
  try {
    worker.setResultDir(resultDir)
    assert.equal(worker.health.capabilities.vision.supported, true)
    const submitted = invokeClient({ stateDir: worker.stateDir, resultDir, key: 'unknown-model-key', task: 'Modality must be known.', inputFiles: [source], vision: true })
    assert.equal(submitted.status, 0, `${submitted.stdout} ${submitted.stderr}`)
    const done = await waitForTerminal(worker.stateDir, submitted.json.job_id, 15000)
    assert.equal(done.result.state, 'error')
    assert.equal(done.result.errors[0].code, 'VISION_MODEL_CAPABILITY_UNKNOWN')
    assert.equal(worker.capture.resolveCalls, 1)
    assert.equal(worker.capture.admittedCalls, 0)
    assert.equal(worker.capture.creates, 0)
    assert.equal(worker.capture.followups.length, 0)
  } finally {
    await worker.stop()
  }
  return 'queued request reached executor; absent inputModalities returned a clear early error with no attachment call, agent or followup'
})

test('worker_rejects_corrupt_png_and_bad_attachment_reference_without_followup', async () => {
  const PNG_MAGIC = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])
  const corrupt = Buffer.concat([PNG_MAGIC, Buffer.from('not a decodable png')])
  for (const [label, data, workerOptions, expected] of [
    ['corrupt', corrupt, {}, 'VISION_ATTACHMENT_REJECTED'],
    ['badref', PNG, { attachmentsMode: 'invalid-ref' }, 'VISION_ATTACHMENT_RESPONSE_INVALID'],
  ]) {
    const root = newTemp(`worker-${label}`)
    const resultDir = path.join(root, 'result')
    const source = sourceFixture(root, data)
    const worker = await makeWorker(workerOptions)
    try {
      worker.setResultDir(resultDir)
      const submitted = invokeClient({ stateDir: worker.stateDir, resultDir, key: `worker-${label}-key`, task: 'Bad admission must not send text.', inputFiles: [source], vision: true })
      assert.equal(submitted.status, 0, `${submitted.stdout} ${submitted.stderr}`)
      const done = await waitForTerminal(worker.stateDir, submitted.json.job_id, 15000)
      assert.equal(done.result.state, 'error')
      assert.equal(done.result.errors[0].code, expected)
      assert.equal(worker.capture.admittedCalls, 1)
      assert.equal(worker.capture.creates, 0)
      assert.equal(worker.capture.followups.length, 0)
      const resultText = JSON.stringify(done.result)
      assert.equal(resultText.includes(data.toString('base64')), false)
      assert.equal(resultText.includes(source), false)
    } finally {
      await worker.stop()
    }
  }
  return 'Pillow reject and missing attachmentId both stop at admission with one attempt, no text fallback, no agent/followup'
})

test('worker_without_vision_services_announces_unsupported_but_keeps_text_jobs', async () => {
  const root = newTemp('worker-text-only-services')
  const stateDir = path.join(root, 'state')
  const resultDir = path.join(root, 'result')
  const source = sourceFixture(root, PNG)
  const task = 'Summarize the text task; no vision was requested.'
  const worker = await makeWorker({ attachmentsMode: 'missing' })
  let stopped = false
  try {
    assert.equal(worker.health.capabilities.vision.supported, false)
    assert.match(worker.health.capabilities.vision.reason, /attachments|llm|unavailable/i)
    assert.equal(worker.health.required_services_ok, true)
    const refused = invokeClient({ stateDir: worker.stateDir, resultDir: path.join(root, 'refused-result'), key: 'refused-vision-key', task: 'Try vision.', inputFiles: [source], vision: true })
    assert.equal(refused.status, 2, `${refused.stdout} ${refused.stderr}`)
    assert.equal(refused.json.error.code, 'VISION_UNSUPPORTED')
    worker.setResultDir(resultDir)
    const submitted = invokeClient({ stateDir: worker.stateDir, resultDir, key: 'text-worker-key', task, inputFiles: [source], vision: false })
    assert.equal(submitted.status, 0, `${submitted.stdout} ${submitted.stderr}`)
    const done = await waitForTerminal(worker.stateDir, submitted.json.job_id, 15000)
    assert.equal(done.result.state, 'succeeded')
    assert.equal(worker.capture.admittedCalls, 0)
    assert.equal(worker.capture.followups.length, 1)
    assert.deepEqual(worker.capture.followups[0].content.map((part) => part.type), ['text'])
    assert.equal(worker.capture.followups[0].content[0].text.includes('=== TASK ==='), true)
    await worker.stop()
    stopped = true
  } finally {
    if (!stopped) await worker.stop()
  }
  return 'vision capability false and explicit request refused, while legacy text job still reaches one text followup with no attachment service'
})

const report = await runTests(tests, path.join(HERE, 'results', 'integration-results.json'))
fs.rmSync(TMP_ROOT, { recursive: true, force: true })
process.exitCode = report.failed > 0 ? 1 : 0
