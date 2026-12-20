# Run from the Seneschal root. New jobs need only a local JSON manifest and batch name.
param([Parameter(Mandatory)][ValidateSet("prepare","observe","packet","repair","mesh","inspect","pack","report")][string]$Step,
      [Parameter(Mandatory)][ValidatePattern('^[a-z0-9_-]+$')][string]$Name,
      [string]$Items,[string]$Godot='C:\Deepseek\_tools\godot-4.8\Godot_v4.8-stable_win64_console.exe',
      [string]$Blender='C:\Program Files\Blender Foundation\Blender 5.2\blender.exe')
$ErrorActionPreference='Stop'
$root=Join-Path $env:LOCALAPPDATA 'Seneschal\Views'
$shared=Join-Path $env:LOCALAPPDATA 'Comfy-Desktop\ComfyUI-Shared'
$comfy=Join-Path $env:LOCALAPPDATA 'Comfy-Desktop\ComfyUI-Installs\ComfyUI\ComfyUI'
$cp="$comfy\.venv\Scripts\python.exe"
$mp="$root\Molmo3\venv\Scripts\python.exe"
$dir=$PSScriptRoot
$src=Split-Path $dir
$run=Join-Path $PWD "outputs\$Name"
$graphs="$run\templates"
function Invoke-FivePython([string]$Program,[string[]]$Params,[string]$Python=$cp) {
    & $Python -I -B -X utf8 $Program @Params
    if ($LASTEXITCODE -ne 0) {throw "Stopped at $Program"}
}
if($Step -in "prepare","observe","repair","mesh"){& "$src\launch.ps1" Server}
switch($Step){
    prepare {
        if(!$Items -or !(Test-Path -LiteralPath $Items -PathType Leaf)){throw "Specify the artist JSON with -Items"}
        if(Test-Path "$run"){throw "Choose an unused batch name. Check prior submissions before retrying."}
        New-Item -ItemType Directory $run | Out-Null
        Copy-Item -LiteralPath $Items -Destination "$run\items.json"
        Invoke-FivePython "$src\build.py" @("$comfy\.venv\Lib\site-packages\comfyui_workflow_templates_json\templates\3d_pixal3d_multi_views.json",$graphs)
        Invoke-FivePython "$dir\batch.py" @($run,$graphs,"text","turn")
        Invoke-FivePython "$dir\board.py" @($run,"turn")
    }
    observe {Invoke-FivePython "$dir\observe.py" @($run) $mp}
    packet {Invoke-FivePython "$dir\handoff.py" @($run,"descriptions")}
    repair {Invoke-FivePython "$dir\fix.py" @($run,"fix"); Invoke-FivePython "$dir\contact.py" @($run,"fix")}
    mesh {
        $choices=Get-Content "$run\selection.json" -Raw | ConvertFrom-Json -AsHashtable
        foreach($key in $choices.Keys){if($choices[$key] -notin 'turn','fix','alt','rebuild'){throw 'Invalid view source'}}
        Invoke-FivePython "$dir\board.py" @($run,"approved")
        Invoke-FivePython "$dir\batch.py" @($run,$graphs,"mesh")
    }
    inspect {& "$dir\evaluate.ps1" -Run $run -Godot $Godot -Blender $Blender}
    pack {
        Invoke-FivePython "$dir\package.py" @($run)
        & $Blender -b -t 4 --factory-startup --python-exit-code 1 --python "$dir\named_blend.py" -- "$run\Delivery" *> "$run\named.log"
        if ($LASTEXITCODE -ne 0){throw 'Blender verification failed'}
        Invoke-FivePython "$dir\catalog.py" @("$run\Delivery")
        Invoke-FivePython "$dir\final_board.py" @("$run\Delivery")
    }
    report {
        Invoke-FivePython "$dir\results.py" @($run)
        Invoke-FivePython "$dir\board.py" @($run,"mesh")
        Invoke-FivePython "$dir\gallery.py" @($run)
    }
}
