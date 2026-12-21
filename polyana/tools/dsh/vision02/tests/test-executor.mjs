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
  makeExecutorScenario,
  captureDecoded,
  runTests,
} from './helpers/vision-harness.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const PNG_MAGIC = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])

function forbiddenFor(r, data = r.data) {
  return [
    data.toString('base64'),
    r.originalPath,
    ORIGINAL_SENTINEL,
    r.entry.sha256,
    r.path,
    path.basename(r.path),
    r.entry.input_id,
    String(r.entry.bytes),
  ]
}

function assertNoLeak(r, label, value, data = r.data) {
  assertNoForbidden(label, value, forbiddenFor(r, data), assert)
}

const tests = []
const test = (name, fn) => tests.push([name, fn])

test('legacy_without_vision_does_not_touch_attachments', async () => {
  const r = await makeExecutorScenario({ label: 'legacy', attachmentsMode: 'missing' })
  assert.equal(r.result.kind, 'succeeded')
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.resolveCalls, 0)
  assert.equal(r.capture.creates, 1)
  assert.equal(r.capture.followups.length, 1)
  assert.equal(r.capture.followups[0].content.length, 1)
  assert.equal(r.capture.followups[0].content[0].type, 'text')
  assert.match(r.capture.followups[0].content[0].text, /=== TASK ===/)
  assert.equal(r.capture.disposed, 1)
  return 'one text block; zero attachment, resolver or image calls'
})

test('explicit_false_vision_is_text_only', async () => {
  const r = await makeExecutorScenario({ label: 'vision_false', attachmentsMode: 'missing', vision: false, protocol: 'omit' })
  assert.equal(r.result.kind, 'succeeded')
  assert.equal(r.capture.followups.length, 1)
  assert.equal(r.capture.followups[0].content.length, 1)
  assert.equal(r.capture.followups[0].content[0].type, 'text')
  assert.equal(r.capture.admittedCalls, 0)
  return 'explicit false keeps legacy text path'
})

test('png_explicit_selection_uses_one_followup_in_order_and_preserves_bytes', async () => {
  const r = await makeExecutorScenario({ label: 'png_ok', data: PNG, defaultVision: true, fileName: 'selected.png' })
  assert.equal(r.result.kind, 'succeeded')
  assert.equal(r.capture.creates, 1)
  assert.equal(r.capture.admittedCalls, 1)
  assert.equal(r.capture.resolveCalls, 1)
  assert.deepEqual(r.capture.order, ['resolveModel', 'admitPromptContent', 'create', 'followup'])
  assert.equal(r.capture.followups.length, 1)
  assert.equal(r.capture.admittedParts[0][1].mediaType, 'image/png')
  const content = r.capture.followups[0].content
  assert.deepEqual(content.map((part) => part.type), ['text', 'image'])
  assert.equal(content[1].type, 'image')
  assert.equal(typeof content[1].attachment, 'object')
  assert.equal(content[1].attachment.attachmentId, 'offline-double-ref-1')
  assert.equal('image_url' in content[1], false)
  assert.equal(content[1].attachment.data, undefined)
  assert.equal(captureDecoded(r, assert).equals(r.data), true)
  assert.equal(r.capture.followups[0].role, 'user')
  assert.equal(r.capture.disposed, 1)
  assertNoLeak(r, 'prompt', content[0].text)
  assertNoLeak(r, 'result', r.result)
  assertNoLeak(r, 'logs', r.capture.logs)
  return 'one ordered [text,image] followup; Pillow-valid admitted bytes equal staged PNG; selected metadata absent from prompt/result/logs'
})

test('jpeg_explicit_selection_uses_one_followup_and_preserves_bytes', async () => {
  const r = await makeExecutorScenario({ label: 'jpeg_ok', data: JPEG, defaultVision: true, fileName: 'selected.jpg' })
  assert.equal(r.result.kind, 'succeeded')
  assert.equal(r.capture.admittedCalls, 1)
  assert.equal(r.capture.followups.length, 1)
  assert.deepEqual(r.capture.order, ['resolveModel', 'admitPromptContent', 'create', 'followup'])
  assert.deepEqual(r.capture.followups[0].content.map((part) => part.type), ['text', 'image'])
  assert.equal(r.capture.admittedParts[0][1].mediaType, 'image/jpeg')
  assert.equal(captureDecoded(r, assert).equals(JPEG), true)
  assert.equal(r.capture.followups[0].content[1].type, 'image')
  assert.equal('image_url' in r.capture.followups[0].content[1], false)
  assert.equal(r.capture.disposed, 1)
  assertNoLeak(r, 'prompt', r.capture.followups[0].content[0].text)
  return 'Pillow-valid JPEG admitted once; one [text,image] followup; original bytes preserved'
})

test('image_marker_is_not_echoed_to_prompt_result_or_logs', async () => {
  const r = await makeExecutorScenario({ label: 'marked_ok', data: PNG, defaultVision: true })
  assert.equal(r.result.kind, 'succeeded')
  assert.equal(captureDecoded(r, assert).equals(PNG), true)
  const forbidden = [...forbiddenFor(r), 'IMAGE_ONLY_SENTINEL_4D2A']
  assertNoForbidden('prompt', r.capture.followups[0].content[0].text, forbidden, assert)
  assertNoForbidden('result', r.result, forbidden, assert)
  assertNoForbidden('logs', r.capture.logs, forbidden, assert)
  return 'sentinel and base64 absent from model text, result and runtime logs'
})

test('missing_attachment_service_fails_before_agent_or_followup', async () => {
  const r = await makeExecutorScenario({ label: 'missing_service', defaultVision: true, attachmentsMode: 'missing' })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_SERVICE_UNAVAILABLE')
  assert.equal(r.result.usageRaw, null)
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.followups.length, 0)
  assertNoLeak(r, 'error', r.result)
  return 'VISION_SERVICE_UNAVAILABLE; zero agents, resolver calls and followups'
})

test('attachment_service_without_admission_method_is_unavailable', async () => {
  const r = await makeExecutorScenario({ label: 'no_method', defaultVision: true, attachmentsMode: 'no-method' })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_SERVICE_UNAVAILABLE')
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.followups.length, 0)
  return 'admitPromptContent contract required before provider submission'
})

test('unknown_or_unselected_input_id_is_rejected_before_agent', async () => {
  const r = await makeExecutorScenario({ label: 'unknown_id', vision: { mode: 'single_image', input_id: 'not-there' } })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_INPUT_NOT_FOUND')
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.resolveCalls, 0)
  assert.equal(r.capture.followups.length, 0)
  return 'unsubmitted input_id cannot select a file'
})

test('vision_request_with_extra_or_missing_fields_is_not_sniffed', async () => {
  const extra = await makeExecutorScenario({ label: 'extra_fields', vision: { mode: 'single_image', input_id: 'in-001', path: 'C:\\outside.png' } })
  assert.equal(extra.result.errors[0].code, 'VISION_REQUEST_INVALID')
  assert.equal(extra.capture.creates, 0)
  const mode = await makeExecutorScenario({ label: 'bad_mode', vision: { mode: 'auto', input_id: 'in-001' } })
  assert.equal(mode.result.errors[0].code, 'VISION_MODE_UNSUPPORTED')
  assert.equal(mode.capture.creates, 0)
  return 'strict explicit protocol; arbitrary path and auto mode rejected'
})

test('stored_path_escape_is_rejected_before_agent', async () => {
  const r = await makeExecutorScenario({ label: 'escape', defaultVision: true, storedAs: '../escape.bin' })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_INPUT_PATH_ESCAPE')
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.followups.length, 0)
  return 'stored_as outside <job>/input rejected'
})

test('tampered_staged_sha256_is_rejected_without_echoing_id_path_or_hash', async () => {
  const changed = Buffer.from(PNG)
  changed[changed.length - 1] ^= 0x01
  const r = await makeExecutorScenario({ label: 'tampered_hash', defaultVision: true, data: changed, sha: sha256(PNG) })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'INPUT_INTEGRITY_FAILED')
  assert.match(r.result.errors[0].message, /failed integrity verification before vision submission/)
  assert.equal(r.result.errors[0].message.includes('in-001'), false)
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.followups.length, 0)
  assertNoLeak(r, 'error', r.result, changed)
  return 'integrity preflight rejects same-size tamper; message omits input id, path, hashes and bytes'
})

test('tampered_staged_size_is_rejected_before_agent', async () => {
  const changed = Buffer.concat([PNG, Buffer.from('x')])
  const r = await makeExecutorScenario({ label: 'tampered_size', defaultVision: true, data: changed, bytes: PNG.length, sha: sha256(changed) })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'INPUT_INTEGRITY_FAILED')
  assert.match(r.result.errors[0].message, /failed integrity verification before vision submission/)
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.followups.length, 0)
  assertNoLeak(r, 'error', r.result, changed)
  return 'integrity preflight rejects size change with a sanitized vision error'
})

test('oversized_image_is_rejected_before_agent_or_attachment', async () => {
  const { MAX_IMAGE_BYTES } = await import('../plugin/lib/vision.js')
  const r = await makeExecutorScenario({
    label: 'too_large',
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

test('non_png_jpeg_input_is_rejected_before_service_or_agent', async () => {
  const gif = Buffer.from('GIF89a-not-supported')
  const r = await makeExecutorScenario({ label: 'unsupported_type', defaultVision: true, data: gif, fileName: 'not-really.png' })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_IMAGE_TYPE_UNSUPPORTED')
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.followups.length, 0)
  assertNoLeak(r, 'error', r.result, gif)
  return 'GIF bytes with a .png name rejected by magic-byte policy, never by filename'
})

test('corrupt_png_is_rejected_by_pillow_once_without_fallback_or_leak', async () => {
  const corrupt = Buffer.concat([PNG_MAGIC, Buffer.from('this is not a complete png')])
  const r = await makeExecutorScenario({ label: 'corrupt_png', defaultVision: true, data: corrupt })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_ATTACHMENT_REJECTED')
  assert.equal(r.result.errors[0].message.includes('ATTACHMENT_INVALID_IMAGE'), false)
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.admittedCalls, 1, 'exactly one admission attempt, no retry')
  assert.equal(r.capture.followups.length, 0)
  assert.equal(r.capture.disposed, 0)
  assertNoLeak(r, 'error', r.result, corrupt)
  assertNoLeak(r, 'logs', r.capture.logs, corrupt)
  return 'one Pillow-rejected admission; fixed diagnostic; no retry, fallback, agent creation or duplicate send'
})

test('throwing_attachment_service_cannot_echo_base64_into_error_or_logs', async () => {
  const r = await makeExecutorScenario({ label: 'service_throws', defaultVision: true, attachmentsMode: 'throw' })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_ATTACHMENT_REJECTED')
  assert.equal(r.result.errors[0].message.includes('ATTACHMENT_BAD_IMAGE'), false)
  assert.equal(r.capture.admittedCalls, 1)
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.followups.length, 0)
  assertNoLeak(r, 'error', r.result)
  assertNoLeak(r, 'logs', r.capture.logs)
  return 'service message/code/base64 not copied; only a fixed bounded diagnostic is returned'
})

test('malformed_admission_result_is_rejected_before_agent', async () => {
  const r = await makeExecutorScenario({ label: 'bad_admission_result', defaultVision: true, attachmentsMode: 'malformed' })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_ATTACHMENT_RESPONSE_INVALID')
  assert.equal(r.capture.admittedCalls, 1)
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.followups.length, 0)
  return 'returned content must be exactly [text,image]'
})

for (const [mode, label] of [
  ['no-attachment-id', 'missing_attachmentId'],
  ['empty-attachment-id', 'empty_attachmentId'],
  ['wrong-order', 'wrong_part_order'],
  ['changed-text', 'changed_text_block'],
  ['extra-image', 'extra_image_part'],
]) {
  test(`invalid_admission_reference_${label}_is_rejected_before_agent`, async () => {
    const r = await makeExecutorScenario({ label: `invalid_${label}`, defaultVision: true, attachmentsMode: mode })
    assert.equal(r.result.kind, 'error')
    assert.equal(r.result.errors[0].code, 'VISION_ATTACHMENT_RESPONSE_INVALID')
    assert.equal(r.capture.admittedCalls, 1)
    assert.equal(r.capture.creates, 0)
    assert.equal(r.capture.followups.length, 0)
    return `attachments response (${mode}) rejected before agent/followup; real ImageAttachmentRef must have attachmentId`
  })
}

test('explicit_text_only_model_metadata_is_rejected_before_agent', async () => {
  const r = await makeExecutorScenario({ label: 'text_only_model', defaultVision: true, llmModel: { inputModalities: ['text'] } })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_MODEL_UNSUPPORTED')
  assert.equal(r.capture.resolveCalls, 1)
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.followups.length, 0)
  return 'explicit text-only inputModalities rejected before any attachment or provider call'
})

test('unknown_image_modality_is_rejected_before_agent', async () => {
  const r = await makeExecutorScenario({ label: 'unknown_model', defaultVision: true, llmMode: 'unknown' })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_MODEL_CAPABILITY_UNKNOWN')
  assert.equal(r.capture.resolveCalls, 1)
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.followups.length, 0)
  return 'absent inputModalities is unknown, not optimistic support'
})

test('malformed_or_empty_modalities_are_unknown', async () => {
  for (const mode of ['bad-modalities', 'empty-modalities']) {
    const r = await makeExecutorScenario({ label: `badmod_${mode}`, defaultVision: true, llmMode: mode })
    assert.equal(r.result.errors[0].code, 'VISION_MODEL_CAPABILITY_UNKNOWN')
    assert.equal(r.capture.admittedCalls, 0)
    assert.equal(r.capture.creates, 0)
  }
  return 'non-array and empty inputModalities rejected as unknown before service admission'
})

test('missing_or_unusable_llm_resolver_is_unknown_not_skipped', async () => {
  for (const mode of ['missing', 'no-resolver']) {
    const r = await makeExecutorScenario({ label: `llm_${mode}`, defaultVision: true, llmMode: mode })
    assert.equal(r.result.errors[0].code, 'VISION_MODEL_CAPABILITY_UNKNOWN')
    assert.equal(r.capture.admittedCalls, 0)
    assert.equal(r.capture.creates, 0)
  }
  return 'missing ctx.llm or resolveModel rejects; no compatibility guess'
})

test('throwing_resolver_is_unknown_and_does_not_leak_error_text', async () => {
  const r = await makeExecutorScenario({ label: 'resolver_throws', defaultVision: true, resolveThrows: true })
  assert.equal(r.result.errors[0].code, 'VISION_MODEL_CAPABILITY_UNKNOWN')
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.creates, 0)
  assertNoLeak(r, 'error', r.result)
  assertNoLeak(r, 'logs', r.capture.logs)
  return 'resolver exception is replaced by fixed unknown-capability diagnostic with no resolver/base64 leak'
})

test('model_support_requires_both_text_and_image_modalities', async () => {
  for (const inputModalities of [['image'], ['text', 'video'], ['text', 'images'], ['TEXT', 'IMAGE']]) {
    const r = await makeExecutorScenario({ label: 'mod_test', defaultVision: true, llmModel: { inputModalities } })
    if (inputModalities[0] === 'TEXT') {
      assert.equal(r.result.kind, 'succeeded')
      assert.equal(r.capture.admittedCalls, 1)
    } else {
      assert.equal(r.result.errors[0].code, 'VISION_MODEL_UNSUPPORTED')
      assert.equal(r.capture.admittedCalls, 0)
    }
  }
  return 'only declared exact image+text modality tokens pass; synonyms/names are not guessed'
})

test('attachments_property_fallback_is_supported', async () => {
  const r = await makeExecutorScenario({ label: 'property_fallback', defaultVision: true, attachmentsViaProperty: true })
  assert.equal(r.result.kind, 'succeeded')
  assert.equal(r.capture.admittedCalls, 1)
  assert.equal(r.capture.followups.length, 1)
  assert.deepEqual(r.capture.followups[0].content.map((part) => part.type), ['text', 'image'])
  return 'ctx.attachments fallback reaches one admitted followup'
})

test('staged_image_without_explicit_vision_stays_text_only', async () => {
  const r = await makeExecutorScenario({ label: 'text_only_mention', attachmentsMode: 'missing', fileName: 'photo.png', task: 'Do not infer vision from this sentence or the filename photo.png.' })
  assert.equal(r.result.kind, 'succeeded')
  assert.equal(r.capture.admittedCalls, 0)
  assert.equal(r.capture.resolveCalls, 0)
  assert.equal(r.capture.followups.length, 1)
  assert.equal(r.capture.followups[0].content.length, 1)
  return 'input filename and task text mentioning an image do not switch the text-only default'
})

test('missing_or_unexpected_vision_protocol_is_rejected_before_any_service_call', async () => {
  const missing = await makeExecutorScenario({ label: 'protocol_missing', defaultVision: true, protocol: 'omit' })
  assert.equal(missing.result.errors[0].code, 'VISION_PROTOCOL_UNSUPPORTED')
  assert.equal(missing.capture.resolveCalls, 0)
  assert.equal(missing.capture.creates, 0)
  const unexpected = await makeExecutorScenario({ label: 'protocol_unexpected', protocol: 1, attachmentsMode: 'missing' })
  assert.equal(unexpected.result.errors[0].code, 'VISION_PROTOCOL_UNEXPECTED')
  assert.equal(unexpected.capture.resolveCalls, 0)
  assert.equal(unexpected.capture.creates, 0)
  return 'vision requires vision_protocol:1; stray protocol on text request is rejected'
})

test('vision_with_mock_executor_is_rejected_not_silently_ignored', async () => {
  const r = await makeExecutorScenario({ label: 'mock_vision', defaultVision: true, executor: 'mock', attachmentsMode: 'missing' })
  assert.equal(r.result.kind, 'error')
  assert.equal(r.result.errors[0].code, 'VISION_EXECUTOR_UNSUPPORTED')
  assert.equal(r.capture.creates, 0)
  assert.equal(r.capture.followups.length, 0)
  return 'explicit vision never falls back to mock or text executor'
})

const report = await runTests(tests, path.join(HERE, 'results', 'executor-results.json'))
fs.rmSync(TMP_ROOT, { recursive: true, force: true })
process.exitCode = report.failed > 0 ? 1 : 0
