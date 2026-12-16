param([Parameter(Mandatory)][ValidatePattern('^\w+$')]$id)
$ErrorActionPreference='Stop'
$w=$PSScriptRoot
$c="$w/Copy"
$t="C:/Polyana/Tools/Seneschal"
$log="$w/$id/log.txt"
foreach($i in 1..90){
    if((Select-String -Quiet -Path $log -Pattern 'Uncontrolled asset discovery finished') -and (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue)){break}
    Start-Sleep -Seconds 1
}
$editorPid=[int](Get-Content "$w/pid");$owner=(Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue).OwningProcess
if($owner -ne $editorPid) {throw "owner $owner"}
& "$t/.venv/Scripts/python.exe" -I -B -X utf8 "$t/ue59.py" status "$c/AnnaC1.uproject" --pid $editorPid
if($LASTEXITCODE){throw 'status'}
& "$t/.venv/Scripts/python.exe" -I -B -X utf8 "$t/ue59_schemas.py" "$c/AnnaC1.uproject" schema editor_toolset.toolsets.python_scripting.PythonScriptingTools.execute_python | Select-Object -First 14
python -B -X utf8 "$w/mcp.py" check.py
if($LASTEXITCODE){throw 'check'}
foreach ($name in 'traits','node','morph','place','A04','E04','set4','switch'){
    python -B "$w/mcp.py" "$name.py"
    if($LASTEXITCODE){throw $name}
    if($name -in @("A04","E04","set4","switch")){
        foreach($i in 1..90){
            if(Select-String -Path $log -Quiet -Pattern "STUDY DONE $name "){break}
            if(Select-String -Path $log -Quiet -Pattern "LogPython: Error:"){throw $name}
            Start-Sleep -Seconds 1
        }
        if(!(Select-String -Path $log -Quiet -Pattern "STUDY DONE $name ")){throw 'timeout'}
    }
}
Select-String -Path $log -Pattern 'RIG verified|STUDY DONE'
