$ErrorActionPreference='Stop'
$root=(Resolve-Path outputs/gear07round).Path
$worker=(Get-Content "$root/worker.txt" -Raw).Trim()
$patch=(Resolve-Path polyana/tools/dsh/sail.yml).Path
$cli="$env:LOCALAPPDATA/Programs/DeepSeek Harness/resources/runtime/cli/bin/dsh.cmd"
$OutputEncoding=[Text.UTF8Encoding]::new($false)
if((Test-Path "$root/dispatch.log") -or (Test-Path "$worker/submit.json")){throw 'Already submitted'}
Push-Location $worker
try{
if((Get-Location).Path -ne $worker){throw 'Wrong workspace'}
$task='Поставь на выполнение локальному контроллеру одну партию Pixal3D Multi-View. Работай только в текущем каталоге. Проверь в plan.json ровно семь уникальных предметов (три меча, два щита, шлем, лопатка), у каждого FLBR по порядку и разные SHA-256 графов. Если верно, через PowerShell создай submit.json в UTF-8 с JSON массивом семи строк graph в порядке case 1..7. Это команда контроллеру выполнить все семь последовательно по одному разу, без правок. Никаких иных изменений, внешних запросов и повторов. Проверь созданный файл и ответь кратко о постановке. Ожидание выполнения ведет контроллер.'
$task | & $cli headless --patch $patch --json --permission-mode workspace-write --approval-policy never - > "$root/dispatch.log"
if($LASTEXITCODE){throw 'Check status'}
}finally{Pop-Location}
python -B -X utf8 "$PSScriptRoot/roundtrip.py" run
