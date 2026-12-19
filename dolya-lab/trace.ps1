#requires -Version 7.0
[CmdletBinding()]
param(
    [ValidateSet("Checks","Generate")][string]$Target="Checks",
    [string]$Destination=(Join-Path $PSScriptRoot 'bin/trace')
)
$ErrorActionPreference='Stop'
$compiler=Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
$dir=[IO.Path]::GetFullPath($Destination)
[IO.Directory]::CreateDirectory($dir) | Out-Null
$folders=@('Core','Trace')
if($Target -eq 'Checks'){ $folders+='TraceTests' } else { $folders+='TraceTools' }
$options=@('/nologo','/optimize+','/warnaserror+','/platform:x64','/codepage:65001','/utf8output','/r:System.Web.Extensions.dll')
$files=foreach ($part in $folders){
    Get-ChildItem (Join-Path $PSScriptRoot $part) -Filter '*.cs' -File | Sort-Object Name | ForEach-Object {$_.FullName}
}
$out=Join-Path $dir "Trace$Target.exe"
& $compiler @options "/out:$out" @files
if($LASTEXITCODE){throw 'Trace build failed'}
Write-Output $out
