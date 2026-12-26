param(
    [ValidateSet('import','check','capture','smoke','bench','ui')][string]$Mode='smoke',
    [string]$Project='Lab', [string]$Label="", [string]$Test="inventory",
    [string[]]$Orders=@(), [int]$Seconds=200
)
$ErrorActionPreference='Stop'
$root = $PSScriptRoot
$exe=Join-Path $root 'godot/Godot_v4.8-stable_win64_console.exe'
$env:TEMP=Join-Path $root 'tmp'
$env:TMP=$env:TEMP
$target=Join-Path $root $Project
if(!(Test-Path "$root/godot/_sc_") -or !(Test-Path "$target/project.godot")){throw 'Missing private Godot or project'}
if(!$Label){$Label=$Test+'-'+(Get-Date -Format 'MMdd-HHmmssfff')}
if($Label -notmatch '^[a-zA-Z0-9_-]+$' -or $Project -notmatch '^[A-Za-z0-9_-]+$'){throw 'Invalid label/project'}
$out=Join-Path (Split-Path -Parent $root) "50-trials/$Label"
$log=Join-Path $root "logs/$Label-$Mode"
if((Test-Path "$log.out") -or (Test-Path "$log.err")){throw 'Use a new label'}
$opt=@('--audio-driver','Dummy','--path',$target,'--log-file',"$log.log")
switch ($Mode) {
'import' { $opt+=@('--headless','--import') }
'smoke' { $opt+=@('--headless','--quit-after','12') }
'check' { $opt+=@('--headless') }
default { $opt+=@('--windowed','--single-window','--position','-3800,-2400','--resolution','320x180','--disable-vsync') }
}
if($Mode -notin @('import','smoke')){
    if(Test-Path $out){throw 'Use a new output directory'}
    New-Item -ItemType Directory -Path $out | Out-Null
    $opt+=@('--script',"res://QA/$Test.gd",'--',$out.Replace('\','/'))+$Orders
}
if(($opt | Where-Object {$_ -match '\s'})){throw 'Use paths and shot IDs without spaces'}
if($Mode -eq 'capture'){
    if(-not ('HoundCapture.Window' -as [type])){
        Add-Type -Namespace HoundCapture -Name Window -MemberDefinition '[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern bool ShowWindowAsync(System.IntPtr hWnd, int mode);'
    }
}
$proc=Start-Process -FilePath $exe -ArgumentList $opt -WindowStyle Hidden -RedirectStandardOutput "$log.out" -RedirectStandardError "$log.err" -PassThru
if($Mode -eq 'capture'){
    $app=(Resolve-Path "$root/godot/Godot_v4.8-stable_win64.exe").Path
    $until=[DateTime]::UtcNow.AddSeconds(12)
    do{
        $child=Get-CimInstance Win32_Process -Filter "ParentProcessId=$($proc.Id)" | Where-Object { $_.ExecutablePath -eq $app -and $_.CommandLine.Contains($Label) } | Select-Object -First 1
        if($child){
            $handle=(Get-Process -Id $child.ProcessId -ErrorAction SilentlyContinue).MainWindowHandle
            if($handle){[void][HoundCapture.Window]::ShowWindowAsync($handle,0)}
            if((Select-String -Quiet -Pattern '^QA take ' -LiteralPath "$log.out") -and !$handle){break}
        }
        Start-Sleep -Milliseconds 170
    }while(!$proc.HasExited -and [DateTime]::UtcNow -lt $until)
}
if(!$proc.WaitForExit($Seconds*1000)){
  $proc.Kill($true)
  throw "Timeout $Label"
}
$proc.WaitForExit()
$code=$proc.ExitCode
[ordered]@{code=$code;mode=$Mode;project=$Project;test=$Test;orders=$Orders;label=$Label} | ConvertTo-Json | Set-Content -LiteralPath "$log.json" -Encoding utf8
$bad=Select-String -Path "$log.out","$log.err" -Pattern 'ERROR|Parse Error|^Failed|failed=[1-9]|fatal error|WARNING'
$lines=Get-Content -Encoding utf8 -LiteralPath "$log.out"
"Run $Label $Mode ($code)"
$lines | Where-Object {$_ -match '^(QA |GPU |READY |PASS |RESULT |SUMMARY |SCALE |VERIFY |Godot |Vulkan )'} | Select-Object -Last 14
if($code -ne 0 -or $bad -or (Get-Item "$log.err").Length -gt 0){
  $bad | Select-Object -First 12 -ExpandProperty Line
  Get-Content "$log.err" -Tail 10
  throw "Failed $Label, see $log"
}
if($Mode -eq 'import'){if(!($lines -match 'DONE.*(reimport|loading_editor_layout|first_scan_filesystem)')){throw "No import confirmation"}}
elseif($Mode -eq 'smoke'){if(!($lines -match '^READY ')){throw 'No main scene confirmation'}}
elseif(!($lines -match '^RESULT PASS')){throw "Missing test result $Label"}
