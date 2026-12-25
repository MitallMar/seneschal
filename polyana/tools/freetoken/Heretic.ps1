$ErrorActionPreference = 'Stop'
$base = 'http://127.0.0.1:19000/engine'
$model = "$HOME\.freetoken\models\Heretic-v3\Qwen4-35B-A3B-Uncensored-Heretic-v3-UD-IQ4_XS-00001-of-00002.gguf"
try {
    foreach ($part in @($model, $model.Replace('00001-of', '00002-of'))) {
        if (!(Test-Path -LiteralPath $part)) { throw "Missing $part" }
    }
    if (!(Get-Process freetoken-desktop -ErrorAction SilentlyContinue)) {
        Start-Process "$env:LOCALAPPDATA\FreeToken Desktop\freetoken-desktop.exe" -WindowStyle Normal
    }
    $status = $null
    foreach ($i in 1..30) {
        try { $status = Invoke-RestMethod "$base/status" -TimeoutSec 2; break }
        catch { Start-Sleep 1 }
    }
    if (!$status) { throw 'FreeToken Desktop daemon unavailable.' }
    if ($status.running -or $status.starting) {
        if ($status.model -ne $model) { throw 'Another model is active. Stop it in Desktop first.' }
    } else {
        $body = @{
            model = $model
            port = 1919
            args = @('--host','127.0.0.1','--ple-backend','disk','--max-running-requests','1',
                     '--max-seq-len-override','32768','--max-prefill-length','1024',
                     '--moe-strategy','offload','--moe-cache-auto','--moe-cpu-layers','auto',
                     '--kv-reserve-tokens','32768')
        } | ConvertTo-Json
        Invoke-RestMethod "$base/start" -Method Post -ContentType 'application/json' -Body $body | Out-Null
    }
    Write-Host 'Loading Heretic v3. Open Chat in FreeToken Desktop when ready.'
    foreach ($i in 1..120) {
        $health = Invoke-RestMethod "$base/health" -TimeoutSec 10
        if ($health.status -eq 'ok') { Write-Host 'Ready'; return }
        if (!(Invoke-RestMethod "$base/status").running -and $i -gt 3) { break }
        Start-Sleep 2
    }
    throw 'Check FreeToken Desktop logs.'
} catch {
    Write-Warning $_
    Read-Host 'Press Enter to close'
    exit 1
}
