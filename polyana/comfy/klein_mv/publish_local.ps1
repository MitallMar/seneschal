# Run after build.py. Only installs files in the new Seneschal profile and its Desktop counterparts.
param([Parameter(Mandatory)][string]$Graphs)
$ErrorActionPreference='Stop'
$root=Join-Path $env:LOCALAPPDATA 'Seneschal\Views'
$comfy=Join-Path $env:LOCALAPPDATA 'Comfy-Desktop\ComfyUI-Installs\ComfyUI\ComfyUI'
$names=@('01_Klein_Edit','01_Klein_Text','02_MV_Adapter','03_MV_Pixal3D')
if (Test-Path "$Graphs/01_Ustye_Style.json") {$names+='01_Ustye_Style'}
if (Test-Path "$Graphs/02_Klein_Turn.json") {$names+='02_Klein_Turn'}
if (Test-Path "$Graphs/02_MV_Klein_Back.json") {$names+='02_MV_Klein_Back'}
foreach($base in @("$root\server",$comfy)) {
    $nodes=Join-Path $base 'custom_nodes\SeneschalMV'
    $dest=Join-Path $base 'user\default\workflows\Seneschal'
    New-Item -ItemType Directory -Force $nodes,$dest | Out-Null
    foreach($name in $names) {
        $path=Join-Path $Graphs "$name.json"
        $target=Join-Path $dest "$name.json"
        if ((Test-Path $target) -and (Get-FileHash $target).Hash -ne (Get-FileHash $path).Hash) {
            throw "Workflow already edited: $target"
        }
        Copy-Item -LiteralPath $path -Destination $target -Force
    }
    Copy-Item "$PSScriptRoot\__init__.py","$PSScriptRoot\mv_worker.py" -Destination $nodes -Force
}
Copy-Item "$PSScriptRoot\launch.ps1" -Destination $root -Force
$links=Join-Path $root 'Start'
New-Item -ItemType Directory -Path $links -Force | Out-Null
$wsh=New-Object -ComObject WScript.Shell
if (Test-Path "$Graphs/01_Ustye_Style_api.json") {
    $prompt=(Get-Content "$Graphs/01_Ustye_Style_api.json" -Raw | ConvertFrom-Json).PSObject.Properties.Value |
        Where-Object class_type -eq 'StringConcatenate'
    $preset="$env:APPDATA\krita\pykrita\ai_diffusion\styles\flux2-klein.json"
    $styleFile="$env:APPDATA\krita\ai_diffusion\styles\seneschal-ustye.json"
    if ((Test-Path $preset) -and !(Test-Path $styleFile)) {
        $style=Get-Content $preset -Raw | ConvertFrom-Json
        $style.name='Устье · Предметы (Klein 4B)'
        $style.style_prompt='{prompt} '+$prompt.inputs.string_b
        New-Item -ItemType Directory -Force (Split-Path $styleFile) | Out-Null
        $style | ConvertTo-Json -Depth 8 | Set-Content $styleFile -Encoding utf8
    }
}
foreach ($mode in 'Comfy','Krita','Stop') {
    $shortcut=$wsh.CreateShortcut("$links\$mode.lnk")
    $shortcut.TargetPath=(Get-Command pwsh).Source
    $shortcut.Arguments='-NoProfile -File "' + $root + '\launch.ps1" ' + $mode
    $shortcut.WorkingDirectory=$root
    $shortcut.WindowStyle=7
    if($mode -eq 'Krita') {$shortcut.IconLocation="$root\Krita\krita-x64-6.0.5\bin\krita.exe,0"}
    $shortcut.Save()
}
Write-Output $links
