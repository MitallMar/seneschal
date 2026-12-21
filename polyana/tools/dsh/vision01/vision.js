import fs from 'node:fs'
import path from 'node:path'
import { createHash } from 'node:crypto'
import { isPathWithin, normalizePath } from './fsutil.js'
import { resolveExistingNoLinks, sameFilePath } from './integrity.js'

/**
 * Bridge 1.2 vision extension.  This module only handles an explicitly
 * selected staged input; it never looks at request text, a filename or an
 * original_path to decide whether a prompt should contain an image.
 */
export const VISION_MODE = 'single_image'
export const MAX_IMAGE_BYTES = 10 * 1024 * 1024
const MAX_INPUT_ID_LENGTH = 256

export class VisionError extends Error {
  constructor(code, message) {
    super(message)
    this.name = 'VisionError'
    this.code = code
  }
}

function reject(code, message) {
  throw new VisionError(code, message)
}

function own(object, key) {
  return Object.prototype.hasOwnProperty.call(object, key)
}

/**
 * Return null for the default, text-only path.  For a vision request, return
 * a descriptor of the one allowlisted staged input chosen by input_id.
 * Only metadata and paths inside <jobDir>/input are inspected here.
 */
export function selectVisionInput(request, jobDir) {
  const raw = request?.vision
  if (raw === undefined || raw === null || raw === false) return null
  if (typeof raw !== 'object' || Array.isArray(raw)) {
    reject('VISION_REQUEST_INVALID', 'vision must be an object when present.')
  }
  for (const key of Object.keys(raw)) {
    if (key !== 'mode' && key !== 'input_id') {
      reject('VISION_REQUEST_INVALID', 'vision contains an unsupported field.')
    }
  }
  if (raw.mode !== VISION_MODE) {
    reject('VISION_MODE_UNSUPPORTED', `The only supported vision.mode is "${VISION_MODE}".`)
  }
  if (typeof raw.input_id !== 'string' || raw.input_id.length === 0
    || raw.input_id.length > MAX_INPUT_ID_LENGTH || raw.input_id.trim() !== raw.input_id) {
    reject('VISION_INPUT_ID_INVALID', 'vision.input_id must be a non-empty, trimmed input id.')
  }
  if (typeof jobDir !== 'string' || jobDir.length === 0) {
    reject('VISION_JOB_DIR_UNAVAILABLE', 'The job directory is unavailable for vision preflight.')
  }
  const files = request.input_files
  if (!Array.isArray(files)) {
    reject('VISION_INPUT_NOT_FOUND', 'vision.input_id does not name a submitted input.')
  }
  const matches = files.filter((entry) => entry && entry.input_id === raw.input_id)
  if (matches.length === 0) {
    reject('VISION_INPUT_NOT_FOUND', 'vision.input_id does not name a submitted input.')
  }
  if (matches.length !== 1) {
    reject('VISION_INPUT_AMBIGUOUS', 'vision.input_id is not unique in input_files.')
  }
  const entry = matches[0]
  if (typeof entry.stored_as !== 'string' || entry.stored_as.length === 0 || path.isAbsolute(entry.stored_as)) {
    reject('VISION_INPUT_PATH_INVALID', 'The selected input has no safe relative staged path.')
  }
  if (!Number.isSafeInteger(entry.bytes) || entry.bytes <= 0) {
    reject('VISION_IMAGE_SIZE_INVALID', 'The selected image metadata has an invalid byte size.')
  }
  if (typeof entry.sha256 !== 'string' || !/^[0-9a-f]{64}$/i.test(entry.sha256)) {
    reject('VISION_IMAGE_HASH_INVALID', 'The selected image metadata has an invalid SHA-256.')
  }
  if (entry.bytes > MAX_IMAGE_BYTES) {
    reject('VISION_IMAGE_TOO_LARGE', `The selected image exceeds the ${MAX_IMAGE_BYTES}-byte vision cap.`)
  }
  const normalizedJobDir = normalizePath(jobDir)
  const inputDir = path.join(normalizedJobDir, 'input')
  const target = normalizePath(path.join(normalizedJobDir, entry.stored_as))
  if (!isPathWithin(target, inputDir) || sameFilePath(target, inputDir)) {
    reject('VISION_INPUT_PATH_ESCAPE', 'The selected input resolves outside the job input directory.')
  }
  // Deliberately do not expose original_path or the basename beyond the id.
  return Object.freeze({
    inputId: raw.input_id,
    jobDir: normalizedJobDir,
    target,
    bytes: entry.bytes,
    sha256: entry.sha256.toLowerCase(),
  })
}

export function getAttachmentService(ctx) {
  let service
  try {
    if (typeof ctx?.get === 'function') service = ctx.get('attachments')
  } catch { /* the fallback below is still checked */ }
  if (!service) service = ctx?.attachments
  return service
}

export function assertVisionService(ctx) {
  const service = getAttachmentService(ctx)
  if (!service || typeof service.admitPromptContent !== 'function') {
    reject(
      'VISION_SERVICE_UNAVAILABLE',
      'The Harness attachments service is unavailable; no image or text prompt was submitted.',
    )
  }
  return service
}

function supportsImageModality(value) {
  return typeof value === 'string' && ['image', 'images', 'vision', 'visual'].includes(value.toLowerCase())
}

/**
 * Best-effort capability preflight.  If model metadata is not exposed by the
 * supplied context, the attachments adapter and provider remain authoritative.
 * An explicit text-only declaration is always rejected before followup().
 */
export async function assertVisionCapability(ctx, selection) {
  let model = selection?.modelInfo && typeof selection.modelInfo === 'object' ? selection.modelInfo : null
  if (!model) {
    let llm
    try { llm = typeof ctx?.get === 'function' ? ctx.get('llm') : undefined } catch { llm = undefined }
    if (llm && typeof llm.resolveModel === 'function') {
      try {
        const resolved = await llm.resolveModel(selection?.provider, selection?.model)
        if (resolved && typeof resolved === 'object') model = resolved
      } catch { /* unknown metadata is not proof of a negative capability */ }
    }
  }
  if (!model) return { checked: false }
  const candidates = [
    model.inputModalities,
    model.modalities?.input,
    model.capabilities?.inputModalities,
    model.capabilities?.input,
  ]
  for (const value of candidates) {
    if (!Array.isArray(value) || value.length === 0) continue
    const explicitlyTextOnly = !value.some(supportsImageModality)
      && value.every((item) => typeof item === 'string')
    if (explicitlyTextOnly) {
      reject('VISION_MODEL_UNSUPPORTED', 'The selected model declares no image input modality.')
    }
  }
  const flags = [
    model.supportsImages, model.supportsVision, model.capabilities?.images,
    model.capabilities?.vision, model.capabilities?.inputImages,
  ]
  if (flags.some((value) => value === false)) {
    reject('VISION_MODEL_UNSUPPORTED', 'The selected model declares image capability to be unavailable.')
  }
  return { checked: true }
}

function detectImageType(bytes) {
  const png = bytes.length >= 8
    && bytes[0] === 0x89 && bytes[1] === 0x50 && bytes[2] === 0x4e && bytes[3] === 0x47
    && bytes[4] === 0x0d && bytes[5] === 0x0a && bytes[6] === 0x1a && bytes[7] === 0x0a
  if (png) return 'image/png'
  if (bytes.length >= 3 && bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff) return 'image/jpeg'
  return null
}

function abort(signal) {
  if (signal?.aborted) reject('VISION_ABORTED', 'Image preparation was aborted before model submission.')
}

/**
 * Read only the verified staged copy, with bounded I/O and a hash check on the
 * exact bytes actually admitted.  original_path is never read or resolved.
 */
export function readVerifiedImage(selected, signal) {
  let fd = null
  try {
    abort(signal)
    resolveExistingNoLinks(selected.target)
    const before = fs.lstatSync(selected.target, { bigint: true })
    if (before.isSymbolicLink() || !before.isFile() || before.nlink !== 1n) {
      reject('VISION_IMAGE_PATH_INVALID', 'The selected staged image is not one plain independent file.')
    }
    if (Number(before.size) !== selected.bytes) {
      reject('VISION_IMAGE_SIZE_MISMATCH', 'The selected staged image changed size after submission.')
    }
    fd = fs.openSync(selected.target, 'r')
    const opened = fs.fstatSync(fd, { bigint: true })
    if (!opened.isFile() || opened.nlink !== 1n || Number(opened.size) !== selected.bytes) {
      reject('VISION_IMAGE_CHANGED', 'The selected staged image changed while it was being opened.')
    }
    const bytes = Buffer.alloc(selected.bytes)
    let offset = 0
    while (offset < bytes.length) {
      abort(signal)
      const count = fs.readSync(fd, bytes, offset, bytes.length - offset, offset)
      if (count <= 0) reject('VISION_IMAGE_CHANGED', 'The selected staged image became shorter while it was being read.')
      offset += count
    }
    const extra = Buffer.alloc(1)
    if (fs.readSync(fd, extra, 0, 1, bytes.length) !== 0) {
      reject('VISION_IMAGE_CHANGED', 'The selected staged image grew while it was being read.')
    }
    const actual = createHash('sha256').update(bytes).digest('hex')
    if (actual !== selected.sha256) {
      reject('VISION_IMAGE_HASH_MISMATCH', 'The selected staged image does not match its submitted SHA-256.')
    }
    const mediaType = detectImageType(bytes)
    if (!mediaType) {
      reject('VISION_IMAGE_TYPE_UNSUPPORTED', 'Only PNG and JPEG magic bytes are supported for image admission.')
    }
    return { bytes, mediaType }
  } catch (error) {
    if (error instanceof VisionError) throw error
    reject('VISION_IMAGE_READ_FAILED', `The selected staged image could not be read safely (${String(error?.code || 'I/O error')}).`)
  } finally {
    if (fd !== null) {
      try { fs.closeSync(fd) } catch { /* the verified bytes are already detached */ }
    }
  }
}

function safeAttachmentCode(error) {
  const raw = error && typeof error === 'object' ? (error.code || error.name) : ''
  const code = String(raw || 'REJECTED').toUpperCase().replace(/[^A-Z0-9_]/g, '_').slice(0, 64)
  return code || 'REJECTED'
}

function rejectedByAttachmentService(error) {
  // Do not copy arbitrary service messages: a validator may quote filenames or
  // content.  Keep only a bounded machine code and a fixed diagnostic text.
  const code = safeAttachmentCode(error)
  return new VisionError(
    'VISION_ATTACHMENT_REJECTED',
    `The attachments service rejected the selected image (code ${code}). No model call was made.`,
  )
}

/**
 * Admit exactly one text part plus one PNG/JPEG part through the public
 * attachments service and return the internal first-message content blocks.
 * The text passed here is the unchanged normal bridge prompt.
 */
export async function prepareVisionContent({ ctx, selected, prompt, signal }) {
  const attachments = assertVisionService(ctx)
  const { bytes, mediaType } = readVerifiedImage(selected, signal)
  let encoded = bytes.toString('base64')
  let admitted
  try {
    admitted = await attachments.admitPromptContent([
      { type: 'text', text: prompt },
      { type: 'image', data: encoded, mediaType },
    ])
  } catch (error) {
    throw rejectedByAttachmentService(error)
  } finally {
    encoded = ''
  }
  if (!Array.isArray(admitted) || admitted.length !== 2) {
    reject('VISION_ATTACHMENT_RESPONSE_INVALID', 'The attachments service returned an unexpected prompt-content shape.')
  }
  const texts = admitted.filter((part) => part && part.type === 'text' && typeof part.text === 'string')
  const images = admitted.filter((part) => part && part.type === 'image')
  if (texts.length !== 1 || images.length !== 1 || !images[0].attachment
    || typeof images[0].attachment !== 'object') {
    reject('VISION_ATTACHMENT_RESPONSE_INVALID', 'The admitted prompt does not contain exactly one text block and one attachment block.')
  }
  return [
    { type: 'text', text: texts[0].text },
    { type: 'image', attachment: images[0].attachment },
  ]
}

export function visionFailure(error) {
  if (error instanceof VisionError) {
    return {
      code: error.code,
      message: error.message,
      stage: 'vision-preflight',
      retryable: false,
    }
  }
  // Unexpected failures are deliberately not echoed: they may contain paths,
  // prompt text, or binary-admission internals.
  return {
    code: 'VISION_PREFLIGHT_FAILED',
    message: 'Vision preflight failed without submitting a model call.',
    stage: 'vision-preflight',
    retryable: false,
  }
}
