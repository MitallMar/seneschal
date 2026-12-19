#requires -Version 7.0
param([string]$Destination=(Join-Path $PSScriptRoot 'bin/layers'))
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath($Destination)
[IO.Directory]::CreateDirectory($root) | Out-Null
$out=Join-Path $root 'Strata.exe'
$files=foreach ($part in 'Core','Trace','Strata'){
    Get-ChildItem (Join-Path $PSScriptRoot $part) -Filter '*.cs' -File | Sort-Object Name | ForEach-Object {$_.FullName}
}
& "$env:WINDIR/Microsoft.NET/Framework64/v4.0.30319/csc.exe" /nologo /optimize+ /warnaserror+ /platform:x64 /codepage:65001 /utf8output /r:System.Web.Extensions.dll "/out:$out" @files
if($LASTEXITCODE){throw 'Strata build failed'}
Write-Output $out
