param([string]$Lab='C:/Polyana/00/03_Codex/Humanoit01',[switch]$Check)
$ErrorActionPreference='Stop'
$root=(Resolve-Path $Lab).Path
$src=(Resolve-Path "$root/src").Path
if((git -C $src rev-parse HEAD) -ne '29ef3b4d429ff6211194d36fe369158e784d0e1c'){throw 'Изменилась версия редактора.'}
if(Get-NetTCPConnection -LocalPort 5848,5868 -State Listen -ErrorAction SilentlyContinue){throw 'Порт редактора или Companion занят.'}
$env:HUMANOIT_HOME="$root/home"
$env:TEMP="$root/tmp"
$env:TMP=$env:TEMP
$env:UV_CACHE_DIR="$root/home/Caches/uv"
$env:UV_PYTHON_INSTALL_DIR="$root/home/Runtimes/python"
$stamp=Get-Date -Format yyyyMMdd-HHmmss
$children=@()
try{
    foreach($service in @(@('companion/main.mjs',5868),@('scripts/start-editor.mjs',5848))){
        $port=$service[1]
        $log="$root/logs/$stamp-$port"
        $child=Start-Process -WindowStyle Hidden -FilePath (Get-Command node.exe).Source -WorkingDirectory $src -ArgumentList $service[0] -RedirectStandardOutput "$log.out" -RedirectStandardError "$log.err" -PassThru
        $children+=$child
        $until=(Get-Date).AddSeconds(150)
        do {
            if($child.HasExited -or (Get-Date) -gt $until){throw "Проверить $log.err"}
            Start-Sleep -Milliseconds 750
        } until((Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue).OwningProcess -eq $child.Id)
        "Порт $port готов"
    }
    $url='http://localhost:5848/editor'
    if((Invoke-WebRequest -UseBasicParsing $url -TimeoutSec 6).Content -notlike '*Humanoit Editor*'){throw 'Нет ожидаемой страницы'}
    "Откройте в Chrome или Edge $url"
    if(!$Check){$null=Read-Host 'После сохранения проекта нажмите Enter для остановки редактора'}
}finally{
    foreach($child in $children){if(!$child.HasExited){Stop-Process -InputObject $child}}
}
