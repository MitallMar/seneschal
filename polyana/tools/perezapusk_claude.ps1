# Перезапуск / запуск приложения Claude (версия из Microsoft Store).
#
#   -Mode restart  закрыть Claude и открыть заново (по умолчанию)
#   -Mode start    только открыть, если Claude не запущен (для автозапуска)
#   -Delay N       подождать N секунд перед началом, чтобы тот, кто
#                  запустил скрипт, успел получить ответ (по умолчанию 10)
#
# Журнал: C:\Polyana\Tools\perezapusk_claude.log
#
# Запускать НЕ из самого Claude, а отдельным процессом через WMI - тогда
# скрипт переживает закрытие Claude:
#   powershell -NoProfile -Command "Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File C:\Polyana\Tools\perezapusk_claude.ps1 -Mode restart'}"

param(
  [ValidateSet('restart', 'start')][string]$Mode = 'restart',
  [int]$Delay = 10
)

$log = 'C:\Polyana\Tools\perezapusk_claude.log'
$app = 'shell:AppsFolder\Claude_pzs8sxrjxfjjc!Claude'

function L($m) {
  $t = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
  Add-Content -Path $log -Value "$t  $m" -Encoding UTF8
}

# Журнал не даём разрастись: оставляем последние 400 строк
if (Test-Path $log) {
  $old = Get-Content -Path $log -Encoding UTF8 -ErrorAction SilentlyContinue
  if ($old.Count -gt 400) { $old[-400..-1] | Set-Content -Path $log -Encoding UTF8 }
}

# Только один перезапуск одновременно
$mutex = New-Object System.Threading.Mutex($false, 'Global\PolyanaClaudeRestart')
if (-not $mutex.WaitOne(0)) { L 'уже идёт другой перезапуск - выхожу'; exit 2 }

# Процессы именно приложения Claude из Store (а не, например, Claude Code в консоли)
function Get-ClaudeProcs {
  Get-CimInstance Win32_Process -Filter "Name='claude.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.ExecutablePath -like '*\WindowsApps\Claude_*' }
}
# Главный процесс - тот, чей родитель не Claude
function Get-ClaudeMain {
  $all = @(Get-ClaudeProcs)
  $ids = $all | ForEach-Object { $_.ProcessId }
  $all | Where-Object { $ids -notcontains $_.ParentProcessId }
}
# Все потомки процесса (мосты MCP: uvx -> uv -> mcp-proxy / blender-mcp)
function Get-Descendants($rootId) {
  $procs = Get-CimInstance Win32_Process
  $result = @(); $queue = @($rootId)
  while ($queue.Count -gt 0) {
    $id = $queue[0]; $queue = @($queue | Select-Object -Skip 1)
    $kids = @($procs | Where-Object { $_.ParentProcessId -eq $id })
    $result += $kids
    $queue += @($kids | ForEach-Object { $_.ProcessId })
  }
  $result
}

function Stop-Claude {
  $main = @(Get-ClaudeMain)
  if ($main.Count -eq 0) { L 'Claude не запущен - закрывать нечего'; return $true }

  # Запоминаем мосты, чтобы не осталось «сирот» после закрытия
  $bridges = @()
  foreach ($m in $main) {
    $bridges += @(Get-Descendants $m.ProcessId | Where-Object { $_.Name -ne 'claude.exe' })
  }
  L ("закрываю Claude (главный PID {0}), мостов-потомков: {1}" -f (($main | ForEach-Object { $_.ProcessId }) -join ','), $bridges.Count)

  # 1) по-хорошему: как крестиком окна
  foreach ($m in $main) {
    $p = Get-Process -Id $m.ProcessId -ErrorAction SilentlyContinue
    if ($p -and $p.MainWindowHandle -ne 0) { [void]$p.CloseMainWindow() }
  }
  $end = (Get-Date).AddSeconds(10)
  while ((Get-Date) -lt $end -and @(Get-ClaudeProcs).Count -gt 0) { Start-Sleep -Seconds 1 }

  # 2) Claude при закрытии окна может просто свернуться в трей - тогда принудительно
  if (@(Get-ClaudeProcs).Count -gt 0) {
    L 'окно закрыто, но процесс жив (свёрнут в трей?) - завершаю принудительно'
    foreach ($m in $main) { & taskkill.exe /PID $m.ProcessId /T /F *> $null }
    $end = (Get-Date).AddSeconds(15)
    while ((Get-Date) -lt $end -and @(Get-ClaudeProcs).Count -gt 0) { Start-Sleep -Seconds 1 }
  }

  # 3) добить оставшиеся мосты, если они пережили родителя
  foreach ($b in $bridges) {
    if (Get-Process -Id $b.ProcessId -ErrorAction SilentlyContinue) {
      L ("добиваю оставшийся мост {0} (PID {1})" -f $b.Name, $b.ProcessId)
      Stop-Process -Id $b.ProcessId -Force -ErrorAction SilentlyContinue
    }
  }

  if (@(Get-ClaudeProcs).Count -gt 0) { L '[!] Claude не закрылся'; return $false }
  L 'Claude закрыт'
  return $true
}

function Start-Claude {
  for ($try = 1; $try -le 3; $try++) {
    L "открываю Claude (попытка $try)"
    if ($try -lt 3) { Start-Process -FilePath 'explorer.exe' -ArgumentList $app }
    else { Start-Process -FilePath $app }   # запасной способ
    $end = (Get-Date).AddSeconds(60)
    while ((Get-Date) -lt $end) {
      if (@(Get-ClaudeMain).Count -gt 0) {
        L ('Claude запущен (PID {0})' -f ((Get-ClaudeMain | ForEach-Object { $_.ProcessId }) -join ','))
        return $true
      }
      Start-Sleep -Seconds 2
    }
    L "[!] за 60 с процесс Claude не появился"
  }
  return $false
}

# Проверка: подняли ли мосты MCP (unreal, blender и др.) свои процессы
function Report-Bridges {
  $end = (Get-Date).AddSeconds(120); $names = @()
  while ((Get-Date) -lt $end) {
    $main = @(Get-ClaudeMain)
    if ($main.Count -gt 0) {
      $names = @(Get-Descendants $main[0].ProcessId |
                 Where-Object { $_.Name -notin @('claude.exe', 'uvx.exe', 'uv.exe', 'conhost.exe') } |
                 ForEach-Object { $_.Name })
      if ($names.Count -gt 0) { Start-Sleep -Seconds 10; break }
    }
    Start-Sleep -Seconds 3
  }
  $main = @(Get-ClaudeMain)
  if ($main.Count -gt 0) {
    $names = @(Get-Descendants $main[0].ProcessId |
               Where-Object { $_.Name -notin @('claude.exe', 'uvx.exe', 'uv.exe', 'conhost.exe') } |
               ForEach-Object { $_.Name })
  }
  if ($names.Count -gt 0) { L ('мосты MCP запущены: ' + (($names | Sort-Object -Unique) -join ', ')) }
  else { L '[!] за 2 мин мосты MCP не появились - смотреть AppData\Local\Claude\logs\mcp.log' }
  foreach ($port in 8000, 9876) {
    $up = [bool](Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
    L ("порт {0} ({1}): {2}" -f $port, $(if ($port -eq 8000) { 'Unreal' } else { 'Blender' }), $(if ($up) { 'слушает' } else { 'закрыт' }))
  }
}

try {
  L "=== старт: режим $Mode, пауза $Delay с ==="
  if ($Delay -gt 0) { Start-Sleep -Seconds $Delay }

  if ($Mode -eq 'start' -and @(Get-ClaudeMain).Count -gt 0) {
    L 'Claude уже запущен - ничего не делаю'
    exit 0
  }
  if ($Mode -eq 'restart') {
    if (-not (Stop-Claude)) { L 'перезапуск отменён: Claude не закрылся'; exit 1 }
    Start-Sleep -Seconds 3
  }
  if (-not (Start-Claude)) { L '[!] Claude не запустился после трёх попыток'; exit 1 }
  Report-Bridges
  L '=== готово ==='
  exit 0
}
catch {
  L ("[!] ошибка: " + $_.Exception.Message)
  # Главное - чтобы Claude в итоге был запущен
  if (@(Get-ClaudeMain).Count -eq 0) { [void](Start-Claude) }
  exit 1
}
finally {
  $mutex.ReleaseMutex()
}
