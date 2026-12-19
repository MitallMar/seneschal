import { spawnSync } from 'node:child_process'
import { statSync } from 'node:fs'
import path from 'node:path'

// Resolve before the bridge marks the attempt as started. Never wrap queue
// itself: a nonzero exit after queue starts has an ambiguous delivery outcome.
export function registeredCodex(env, spawn = spawnSync, stat = statSync) {
  try {
    const shell = path.join(env.SystemRoot, 'System32/WindowsPowerShell/v1.0/powershell.exe')
    const script = path.join(env.LOCALAPPDATA, 'SeneschalBridge12/resolve-codex.ps1')
    const run = spawn(shell, ['-NoProfile', '-NonInteractive', '-File', script], {
      shell: false, windowsHide: true, timeout: 8000, env, encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore'],
    })
    if (run.error || run.status !== 0) return null
    const bin = run.stdout.trim()
    if (!path.isAbsolute(bin) || /[\r\n]/.test(bin) || path.basename(bin).toLowerCase() !== 'codex.exe') return null
    return stat(bin).isFile() ? bin : null
  } catch {
    return null // transient package replacement: use the existing retryable path
  }
}
