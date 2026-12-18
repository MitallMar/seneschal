[CmdletBinding()]
param(
    [ValidateSet('Lab','Checks')][string]$Target = 'Lab',
    [string]$Destination = (Join-Path $PSScriptRoot 'bin')
)
$ErrorActionPreference = 'Stop'
$compiler = Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
if (!(Test-Path -LiteralPath $compiler)) { throw 'Windows x64 and .NET Framework 4.8 are required.' }
$directory = [IO.Path]::GetFullPath($Destination)
[IO.Directory]::CreateDirectory($directory) | Out-Null
$options = @('/nologo','/optimize+','/warnaserror+','/platform:x64','/codepage:65001','/r:System.Drawing.dll','/r:System.Windows.Forms.dll')
$options += @('/r:System.Web.Extensions.dll','/utf8output')
$folders = @('Core','Atlas')
if ($Target -eq 'Lab') {
    $out = Join-Path $directory 'Labyrinth.exe'
    . (Join-Path $PSScriptRoot 'Icon.ps1')
    $icon = Join-Path $directory 'Labyrinth.ico'
    New-AtlasIcon -FileName $icon
    $options += @('/target:winexe','/main:Dolya.Lab.Program',"/win32icon:$icon")
} else {
    $out = Join-Path $directory 'Checks.exe'
    $options += @('/target:exe','/main:Dolya.Lab.Checks')
    $folders += 'Tests'
}
$files = foreach ($part in $folders) {
    $folder = Join-Path $PSScriptRoot $part
    if (Test-Path -LiteralPath $folder) {
        Get-ChildItem -LiteralPath $folder -Filter '*.cs' -File | Sort-Object Name | ForEach-Object { $_.FullName }
    }
}
& $compiler @options "/out:$out" @files
if ($LASTEXITCODE -ne 0) { throw 'Compilation failed.' }
Write-Output $out
