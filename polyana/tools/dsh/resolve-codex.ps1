# Windows PowerShell, one lookup per app-server start or queue attempt.
$ErrorActionPreference='Stop'
$packages=@(Get-AppxPackage -Name OpenAI.Codex | Where-Object {
    $_.PackageFamilyName -eq 'OpenAI.Codex_2p2nqsd0c76g0' -and $_.InstallLocation
})
if ($packages.Count -ne 1) {throw 'Expected one registered Codex desktop package'}
$bin=Join-Path $packages[0].InstallLocation 'app\resources\codex.exe'
if (!(Test-Path -LiteralPath $bin -PathType Leaf)) {throw 'Codex CLI not available in registered package'}
if ($MyInvocation.InvocationName -ne '&') {
    [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
}
$bin
