import fs from 'node:fs'
import path from 'node:path'
import { spawnSync } from 'node:child_process'
import { HERE, newTemp } from './vision-harness.mjs'

export const CLIENT_PATH = path.join(HERE, '..', 'bin', 'dsh-bridge.ps1')
export const VERSION = '1.2.1'

export function supportedVisionCapability(overrides = {}) {
  return {
    supported: true,
    protocol: 1,
    modes: ['single_image'],
    media_types: ['image/png', 'image/jpeg'],
    explicit_only: true,
    default_mode: 'text',
    requires_input_id: true,
    ...overrides,
  }
}

export function writeHealth(stateDir, { version = VERSION, vision = supportedVisionCapability(), extraCapabilities = {} } = {}) {
  fs.mkdirSync(stateDir, { recursive: true })
  const capabilities = { ...extraCapabilities }
  if (vision !== null) capabilities.vision = vision
  const health = { version, capabilities }
  fs.writeFileSync(path.join(stateDir, 'health.json'), JSON.stringify(health), 'utf8')
}

export function listJobs(stateDir) {
  const dir = path.join(stateDir, 'jobs')
  if (!fs.existsSync(dir)) return []
  return fs.readdirSync(dir, { withFileTypes: true }).filter((entry) => entry.isDirectory() && /^job-[0-9a-f]{32}$/.test(entry.name)).map((entry) => entry.name)
}

/** Run the real client entrypoint for a command that does not initialize state. */
export function invokeClientCli(args) {
  const dir = newTemp('client-cli')
  const outPath = path.join(dir, 'stdout.txt')
  const errPath = path.join(dir, 'stderr.txt')
  const outFd = fs.openSync(outPath, 'w')
  const errFd = fs.openSync(errPath, 'w')
  let run
  try {
    run = spawnSync('powershell.exe', ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', CLIENT_PATH, ...args], {
      stdio: ['ignore', outFd, errFd],
      windowsHide: true,
      timeout: 60000,
    })
  } finally {
    fs.closeSync(outFd)
    fs.closeSync(errFd)
  }
  const stdout = fs.readFileSync(outPath, 'utf8').trim()
  const stderr = fs.readFileSync(errPath, 'utf8').trim()
  let json = null
  try { json = JSON.parse(stdout) } catch { /* caller sees parse error via null */ }
  fs.rmSync(dir, { recursive: true, force: true })
  return { status: run.status, stdout, stderr, json }
}

/**
 * Run the actual local PowerShell client under Windows PowerShell 5.1.
 * Child stdio uses files inside our workspace (not pipes): the job's Node
 * sandbox disallows piped child-process stdio. No other directory is touched.
 */
export function invokeClient(options) {
  const {
    stateDir,
    resultDir,
    key,
    task,
    inputFiles = [],
    vision = false,
    visionInputId = null,
    executor = 'dsh',
    extraArgs = [],
  } = options
  const args = ['submit', '-Key', key, '-Task', task, '-ResultDir', resultDir, '-Executor', executor]
  if (inputFiles.length > 0) args.push('-InputFile', inputFiles.join(','))
  if (vision) args.push('-Vision')
  if (visionInputId !== null) args.push('-VisionInputId', visionInputId)
  for (const arg of extraArgs) args.push(arg)
  args.push('-StateDir', stateDir)
  if (extraArgs.length > 0) throw new Error('extraArgs are not supported by the isolated client-function driver')

  const callDir = newTemp('client-call')
  const stdoutPath = path.join(callDir, 'stdout.txt')
  const stderrPath = path.join(callDir, 'stderr.txt')
  const requestPath = path.join(callDir, 'client-request.json')
  const payload = {
    Key: key,
    Task: task,
    TaskFile: '',
    InputFile: inputFiles,
    ResultDir: resultDir,
    Constraints: '',
    ConstraintsFile: '',
    Executor: executor,
    MockScenario: 'success',
    MockDelayMs: -1,
    MockOutsidePath: '',
    MockOptionsWerePassed: false,
    NotifyThread: '',
    Vision: Boolean(vision),
    VisionInputId: visionInputId === null ? '' : visionInputId,
  }
  fs.writeFileSync(requestPath, JSON.stringify(payload), 'utf8')
  const driverPath = path.join(HERE, 'helpers', 'client-functions-driver.ps1')
  // -ExecutionPolicy Bypass is process-scoped for this test child only; it
  // does not change the machine/user execution policy or any profile.
  const stdoutFd = fs.openSync(stdoutPath, 'w')
  const stderrFd = fs.openSync(stderrPath, 'w')
  let run
  try {
    run = spawnSync('powershell.exe', ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', driverPath, '-ClientPath', CLIENT_PATH, '-RequestFile', requestPath, '-StateDir', stateDir], {
      stdio: ['ignore', stdoutFd, stderrFd],
      windowsHide: true,
      timeout: 120000,
    })
  } finally {
    fs.closeSync(stdoutFd)
    fs.closeSync(stderrFd)
  }
  const stdout = fs.existsSync(stdoutPath) ? fs.readFileSync(stdoutPath, 'utf8').trim() : ''
  const stderr = fs.existsSync(stderrPath) ? fs.readFileSync(stderrPath, 'utf8').trim() : ''
  let json = null
  let parseError = null
  try {
    json = JSON.parse(stdout)
  } catch (error) {
    parseError = String(error.message || error)
  }
  fs.rmSync(callDir, { recursive: true, force: true })
  return {
    status: run.status,
    signal: run.signal,
    runError: run.error ? String(run.error) : null,
    stdout,
    stderr,
    json,
    parseError,
    args,
  }
}

export function readJob(stateDir, jobId) {
  const jobDir = path.join(stateDir, 'jobs', jobId)
  return {
    jobDir,
    request: JSON.parse(fs.readFileSync(path.join(jobDir, 'request.json'), 'utf8')),
    state: JSON.parse(fs.readFileSync(path.join(jobDir, 'state.json'), 'utf8')),
    result: fs.existsSync(path.join(jobDir, 'result.json')) ? JSON.parse(fs.readFileSync(path.join(jobDir, 'result.json'), 'utf8')) : null,
    events: fs.existsSync(path.join(jobDir, 'events.jsonl')) ? fs.readFileSync(path.join(jobDir, 'events.jsonl'), 'utf8') : '',
  }
}

export async function waitFor(condition, { timeoutMs = 15000, intervalMs = 30, label = 'condition' } = {}) {
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    const value = condition()
    if (value) return value
    await new Promise((resolve) => setTimeout(resolve, intervalMs))
  }
  throw new Error(`Timed out waiting for ${label}`)
}

export async function waitForTerminal(stateDir, jobId, timeoutMs = 15000) {
  return waitFor(() => {
    const jobDir = path.join(stateDir, 'jobs', jobId)
    const statePath = path.join(jobDir, 'state.json')
    if (!fs.existsSync(statePath)) return false
    try {
      const state = JSON.parse(fs.readFileSync(statePath, 'utf8'))
      if (state.terminal === true && fs.existsSync(path.join(jobDir, 'result.json'))) {
        return { state, result: JSON.parse(fs.readFileSync(path.join(jobDir, 'result.json'), 'utf8')) }
      }
    } catch {
      return false
    }
    return false
  }, { timeoutMs, label: `terminal state for ${jobId}` })
}
