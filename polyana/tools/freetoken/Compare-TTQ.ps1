param(
    [Parameter(Mandatory)][ValidateSet('FreeToken','Unsloth')][string]$Engine,
    [Parameter(Mandatory)][int]$Port,
    [Parameter(Mandatory)][string]$OutputFile,
    [hashtable]$Headers = @{}
)
$ErrorActionPreference = 'Stop'
if (Test-Path $OutputFile) { throw 'Choose a new results file' }
$url = "http://127.0.0.1:$Port/v1"
$model = (Invoke-RestMethod "$url/models" -Headers $Headers).data[0].id
if ($model -notlike '*TTQ-RU*') { throw 'Check the active model' }
function Request-Scene([string]$Prompt, [double]$Temperature, [int]$Limit) {
    $payload = @{
        model = $model
        messages = @(@{role='user'; content=$Prompt})
        chat_template_kwargs = @{enable_thinking=$false}
        max_tokens = $Limit
        temperature = $Temperature
        top_p = 0.95
        top_k = 20
        presence_penalty = 0.0
        stream = $false
    }
    if ($Engine -eq 'FreeToken') { $payload.repetition_penalty = 1.0 }
    else { $payload.repeat_penalty = 1.0 }
    $body = $payload | ConvertTo-Json -Depth 6
    $clock = [Diagnostics.Stopwatch]::StartNew()
    $r = Invoke-RestMethod "$url/chat/completions" -Headers $Headers -Method Post -ContentType 'application/json; charset=utf-8' -Body $body -TimeoutSec 120
    $clock.Stop()
    $v = $r.choices[0].message.content
    [pscustomobject]@{
        engine=$Engine; model=$model; prompt=$Prompt; temp=$Temperature
        answer=$v; seconds=$clock.Elapsed.TotalSeconds; tokens=$r.usage.completion_tokens
        thinkingChars=$r.choices[0].message.reasoning_content.Length
        finish=$r.choices[0].finish_reason
    }
}
$null = Request-Scene 'В двух предложениях опиши утро в порту.' 0.65 100
foreach ($t in 1.0,0.65) {
    foreach ($topic in 'обоз застрял в грязи на горной дороге, вдали слышны гончие','мул сбросил мешок с мукой, сержант делит последний хлеб','на рассвете отряд выходит к сгоревшей переправе') {
        $p = "Напиши по-русски сцену из походного дневника средневекового наёмника от первого лица. События: $topic. Живой разговорный язык, диалог. 130–150 слов. Только проза, без пояснений."
        $row = Request-Scene $p $t 550
        $row | ConvertTo-Json -Compress | Add-Content -Encoding utf8 -LiteralPath $OutputFile
        $row | Select-Object temp,seconds,tokens,thinkingChars,finish
    }
}
