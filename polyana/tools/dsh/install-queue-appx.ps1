#requires -Version 7.0
param([Parameter(Mandatory)][string]$Plugin)
$ErrorActionPreference='Stop'
$file=Join-Path $Plugin 'lib/notifications.js'
$module=Join-Path $Plugin 'lib/queue-appx.mjs'
$source=[IO.File]::ReadAllText($file)
$marker='function resolveExecutable(bridge) {'
$hook=@'
function resolveExecutable(bridge) {
  if (bridge.config?.codexQueueCommand === 'seneschal-appx') return registeredCodex(childEnv())
'@
$import="import { registeredCodex } from './queue-appx.mjs'"
if (!$source.StartsWith($import)) {
    if ((Get-FileHash $file).Hash -ne '54CD0068A6A9871956307D13F52AAA068FDDDF849DB1A28E71F6F825E471717D' -or
        $source.IndexOf($marker) -lt 0 -or $source.IndexOf($marker) -ne $source.LastIndexOf($marker)) {
        throw 'Unknown notifications.js. Review bridge build before patching.'
    }
    $source=$import+"`n"+$source.Replace($marker,$hook)
}
if (!$source.Contains($hook)) {throw 'Incomplete queue hook'}
Copy-Item -LiteralPath "$PSScriptRoot/queue-appx.mjs" -Destination $module
[IO.File]::WriteAllText($file,$source)
