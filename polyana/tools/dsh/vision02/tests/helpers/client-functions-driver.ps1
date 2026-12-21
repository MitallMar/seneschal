#requires -Version 5.1
<#
Isolated test driver for the real dsh-bridge.ps1 client functions.

Why this exists: the DSH workspace sandbox grants file writes inside this result
directory but denies WRITE_DAC, so the client's production Initialize-BridgeState
cannot tighten the test state directory's ACL here. This driver parses the real
client file, loads its actual function definitions, pre-creates the state
subdirectories under the job result directory, and calls the exact Show-Submit
path with a PSCustomObject shaped like the client's submit dispatch. It does not
replace request construction, validation, fingerprinting, staging, guarding, or
queue publication. No file outside the result directory is touched.
#>
param(
    [Parameter(Mandatory=$true)][string]$ClientPath,
    [Parameter(Mandatory=$true)][string]$RequestFile,
    [Parameter(Mandatory=$true)][string]$StateDir
)
$ErrorActionPreference = 'Stop'
$tokens = $null
$parseErrors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($ClientPath, [ref]$tokens, [ref]$parseErrors)
if ($parseErrors.Count -gt 0) { throw ("Client parse failed: {0}" -f $parseErrors[0].Message) }
$functions = $ast.FindAll({ param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] }, $true)
foreach ($function in $functions) { Invoke-Expression $function.Extent.Text }

$script:BridgeProtocol = 1
$script:BridgeVersion = '1.2.1'
$script:TestedDshVersion = '0.3.0-rc.4'
$script:StateDirOverride = $StateDir
$script:CommandName = 'submit'
$script:Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$script:Utf8Strict = New-Object System.Text.UTF8Encoding($false, $true)
# Test-only shim for the sandbox limitation: the job sandbox denies WRITE_DAC
# inside the result directory. The production function is otherwise untouched;
# all path-safety, guard, staging and fingerprint logic still runs verbatim.
function Set-BridgeResultDirAcl { param([string]$Path, [string]$Sid) return $true }
$root = [IO.Path]::GetFullPath($StateDir)
foreach ($sub in @('jobs', 'control', 'claims')) {
    [void][IO.Directory]::CreateDirectory((Join-Path $root $sub))
}
$P = Get-Content -LiteralPath $RequestFile -Raw -Encoding UTF8 | ConvertFrom-Json
try {
    Show-Submit -P $P
} catch {
    $data = Get-ErrorBridgeData $_
    Fail-Bridge -Code $data.Code -Message $_.Exception.Message -ExitCode $data.ExitCode -Details $data.Details
}
