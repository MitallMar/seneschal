param([Parameter(Mandatory)][string]$id,[Parameter(Mandatory)][ValidateSet("control","install","play","probe","light")]$task)
$ErrorActionPreference='Stop'
$work=$PSScriptRoot
$tool='C:/Polyana/Tools/Seneschal'
$python="$tool/.venv/Scripts/python.exe"
$project=(Resolve-Path "$work/../../../Anna_C1/UE59_ChinLab/AnnaC1.uproject").Path
$editor=& "$work/start.ps1" $id $task
if(!$editor.Id){throw "Missing process handle"}
$log="$work/$id/log.txt"
$ready=$false
foreach($i in 1..90){
    Start-Sleep -Seconds 2
    if($editor.HasExited){throw "Early exit $id"}
    if((Test-Path $log) -and (Select-String -Quiet -Path $log -Pattern 'Uncontrolled asset discovery finished')){
        $ready=$true
        break
    }
}
if(!$ready){throw "Inspect $log before continuing"}
Start-Sleep -Seconds 4
& $python -I -B -X utf8 "$tool/ue59_schemas.py" $project schema editor_toolset.toolsets.python_scripting.PythonScriptingTools.execute_python > "$work/$id/schema.txt"
if($LASTEXITCODE){throw 'MCP schema'}
& $python -I -B -X utf8 "$work/mcp.py" $id
if($LASTEXITCODE){throw "Inspect $log before repeating"}
if(!$editor.WaitForExit(600000)){throw "Timeout $id"}
Get-Content $log | Select-String 'CHIN DONE|CHIN groups|CHIN bind verified|LogPython: Error|Fatal error' | Select-Object -Last 14
Write-Output "Exit $($editor.ExitCode)"
if($editor.ExitCode -ne 0 -or !(Select-String -Quiet -Path $log -Pattern "CHIN DONE $id")){throw "Failed $id"}
