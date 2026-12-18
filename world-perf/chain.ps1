# Launch once from the originating thread. Wait on process exit, never poll steps.
param([int]$BaselinePid,[string]$Project,[string]$Python,[string]$Origin)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$log='exposure/chain.txt'
try {
    if($Origin -notmatch '^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$'){throw 'Bad origin'}
    $file=[IO.File]::Open((Join-Path $PSScriptRoot 'chain.lock'),'CreateNew','Write','None')
    $file.Close()
    'Ожидание завершения базовой серии' | Set-Content $log
    $base=Get-Process -Id $BaselinePid -ErrorAction SilentlyContinue
    if($base -and $base.ProcessName -eq 'pythonw'){$base.WaitForExit()}
    'Проверка условий продолжения' | Add-Content $log
    & $Python -I -B -X utf8 ./follow.py --launch 2> exposure/chain.err
    $rc=$LASTEXITCODE
    $summary=@("Baseline tick vs event. Follow-up adds depth-weighted exposure and surface recovery. Exit code $rc.")
    foreach($part in 'result','exposure'){
        $summary+=$part
        if(Test-Path "$part/verified.txt"){
            $summary+=@(Get-Content "$part/verified.txt" | Where-Object {
                $_ -match '^(teams days |profile route |Peak RSS MiB |[0-9]+ [0-9]+ (tick|event) |(base|steep) (day|upper30|deep5|month) (none|healer|temple) )' -and $_ -match '^[a-zA-Z0-9 .+-]{1,200}$'
            })
        } else {$summary+='No verified measurements.'}
    }
    $summary | Set-Content exposure/comparison.txt -Encoding utf8
    $env:CODEX_THREAD_ID=$Origin
    $bridge=Join-Path $Project 'polyana/tools/dsh/bridge.ps1'
    'Передача сравнительного отчёта мосту' | Add-Content $log
    $job=& $bridge submit -Key worldperf01-report -TaskName 'Виртуальный мир 01 · сравнение двух серий' -TaskFile "$PSScriptRoot/REPORT_TASK.md" -InputFile "$PSScriptRoot/exposure/comparison.txt" -ConstraintsFile "$PSScriptRoot/report-limit.json"
    $job | ConvertTo-Json -Depth 4 | Set-Content exposure/receipt.json
    $job.job_id | Add-Content $log
} catch {
    $_.Exception.Message | Add-Content $log
    exit 1
}
