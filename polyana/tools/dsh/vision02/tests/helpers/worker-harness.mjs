import path from 'node:path'
import fs from 'node:fs'
import { newTemp, pillowCanDecode } from './vision-harness.mjs'

export async function makeWorker(options = {}) {
  const { createBridge } = await import('../../plugin/lib/bridge.js')
  const { TESTED_DSH_VERSION } = await import('../../plugin/lib/fsutil.js')
  const stateDir = options.stateDir ?? newTemp('worker-state')
  let currentResultDir = options.initialResultDir ?? null

  const capture = {
    creates: 0,
    createArgs: [],
    followups: [],
    admittedCalls: 0,
    admittedParts: [],
    decodedBytes: [],
    runtimeLogs: [],
    disposed: 0,
    order: [],
    resolveCalls: 0,
  }
  const order = (name) => capture.order.push(name)

  let attachments
  if (options.attachmentsMode === 'missing') {
    attachments = undefined
  } else if (options.attachmentsMode === 'no-method') {
    attachments = { saveImages: async () => [] }
  } else {
    attachments = {
      async admitPromptContent(parts) {
        capture.admittedCalls += 1
        order('admitPromptContent')
        capture.admittedParts.push(parts)
        if (options.attachmentsMode === 'throw') {
          const error = new Error(`synthetic validator rejected: ${parts?.[1]?.data}`)
          error.code = 'ATTACHMENT_BAD_IMAGE'
          throw error
        }
        if (Array.isArray(parts) && parts.length === 2 && parts[1]?.type === 'image') {
          const decoded = Buffer.from(parts[1].data, 'base64')
          capture.decodedBytes.push(decoded)
          const check = pillowCanDecode(decoded)
          if (!check.ok) {
            const error = new Error(`synthetic Pillow rejected: ${parts[1].data}`)
            error.code = 'ATTACHMENT_INVALID_IMAGE'
            throw error
          }
        }
        if (options.attachmentsMode === 'invalid-ref') {
          return [parts[0], { type: 'image', attachment: { mediaType: parts[1].mediaType } }]
        }
        return [
          { type: 'text', text: parts[0].text },
          { type: 'image', attachment: { attachmentId: 'offline-double-ref-worker-1', mediaType: parts[1].mediaType, bytes: Buffer.from(parts[1].data, 'base64').length } },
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
      order('followup')
      capture.followups.push(message)
      const start = this.session.seq
      this.session.events = [
        { seq: start + 1, type: 'turn/start', data: {} },
        { seq: start + 2, type: 'assistant/message', data: { message: { role: 'assistant', content: [{ type: 'text', text: 'OFFLINE_WORKER_FOLLOWUP_CAPTURED' }] } } },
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
      order('create')
      capture.createArgs.push(args)
      return handle
    },
  }

  let llm
  if (options.llmMode === 'missing') llm = undefined
  else if (options.llmMode === 'no-resolver') llm = {}
  else {
    llm = {
      async resolveModel(provider, model) {
        capture.resolveCalls += 1
        order('resolveModel')
        if (options.resolveThrows) throw new Error('synthetic resolver failure')
        if (options.llmMode === 'unknown') return { provider, id: model }
        if (options.llmMode === 'text-only') return { provider, id: model, inputModalities: ['text'] }
        return { provider, id: model, inputModalities: ['text', 'image'] }
      },
    }
  }

  const ctx = {
    attachments: options.attachmentsViaProperty ? attachments : undefined,
    get(service) {
      if (service === 'agents') return agents
      if (service === 'fs') return {}
      if (service === 'agentDefaultModel') return { currentSelection: () => selection }
      if (service === 'permissionPresets') return { set() {}, current: () => 'workspace-write' }
      if (service === 'approval') return { overrideOf: () => 'never' }
      if (service === 'sandboxPolicy') return { resolve: () => ({ mode: 'workspace-write', workspaceRoot: currentResultDir }) }
      if (service === 'workingDirectory') return { get: () => currentResultDir }
      if (service === 'sessions') return { async flush() {} }
      if (service === 'attachments') return options.attachmentsViaProperty ? undefined : attachments
      if (service === 'llm') return llm
      return undefined
    },
    on() { return () => {} },
  }
  const bridge = createBridge(ctx, {
    stateDir,
    pollMs: 100,
    dshVersion: options.dshVersion ?? TESTED_DSH_VERSION,
  })
  await bridge.start()
  const healthPath = path.join(stateDir, 'health.json')
  if (!fs.existsSync(healthPath)) throw new Error('worker start did not write health.json')
  const health = JSON.parse(fs.readFileSync(healthPath, 'utf8'))
  return {
    bridge,
    stateDir,
    health,
    healthPath,
    capture,
    ctx,
    setResultDir(dir) { currentResultDir = dir },
    async stop() { await bridge.stop() },
  }
}
