#requires -Version 5.1
param(
    [string]$Root = (Split-Path -Parent $PSScriptRoot)
)
$ErrorActionPreference = 'Stop'
$results = New-Object System.Collections.Generic.List[object]
function Add-TestResult {
    param([string]$Name, [string]$Status, [string]$Details)
    $results.Add([ordered]@{ name = $Name; status = $Status; details = $Details })
    Write-Output ("{0} {1}: {2}" -f $Status.ToUpperInvariant(), $Name, $Details)
}
function Parse-Script {
    param([string]$Path)
    $tokens = $null
    $errors = $null
    $ast = [System.Management.Automation.Language.Parser]::ParseFile($Path, [ref]$tokens, [ref]$errors)
    if ($errors.Count -gt 0) { throw ("{0}: parse error at line {1}: {2}" -f $Path, $errors[0].Extent.StartLineNumber, $errors[0].Message) }
    return $ast
}

$clientPath = Join-Path $Root 'bin/dsh-bridge.ps1'
$projectPath = Join-Path $Root 'project/bridge.ps1'
$fixture = Join-Path $Root 'tests/fixtures/vision-png.png'
$failed = $false
try {
    $clientAst = Parse-Script $clientPath
    $projectAst = Parse-Script $projectPath
    Add-TestResult 'powershell_scripts_parse_in_isolated_ast' 'passed' 'client and project wrapper parsed without syntax errors under Windows PowerShell 5.1'
} catch {
    Add-TestResult 'powershell_scripts_parse_in_isolated_ast' 'failed' $_.Exception.Message
    $failed = $true
}
try {
    $clientParams = @($clientAst.ParamBlock.Parameters | ForEach-Object { $_.Name.VariablePath.UserPath })
    if ($clientParams -notcontains 'Vision') { throw 'client param Vision missing' }
    if ($clientParams -notcontains 'VisionInputId') { throw 'client param VisionInputId missing' }
    $clientText = Get-Content -LiteralPath $clientPath -Raw -Encoding UTF8
    foreach ($needle in @("Vision = [bool]`$Vision", "VisionInputId = `$VisionInputId", "request.Add('vision', `$visionObject)", "request.Add('vision_protocol', 1)", "`$script:BridgeVersion = '1.2.1'")) {
        if (-not $clientText.Contains($needle)) { throw ("client source missing expected text: {0}" -f $needle) }
    }
    Add-TestResult 'client_exposes_and_wires_explicit_vision_parameters' 'passed' 'Vision switch, VisionInputId, vision/vision_protocol request fields and version 1.2.1 are present in the real client'
} catch {
    Add-TestResult 'client_exposes_and_wires_explicit_vision_parameters' 'failed' $_.Exception.Message
    $failed = $true
}
try {
    $projectParams = @($projectAst.ParamBlock.Parameters | ForEach-Object { $_.Name.VariablePath.UserPath })
    if ($projectParams -notcontains 'Vision') { throw 'project param Vision missing' }
    if ($projectParams -notcontains 'VisionInputId') { throw 'project param VisionInputId missing' }
    $functions = @($projectAst.FindAll({ param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq 'Get-BridgeExtraArguments' }, $true))
    if ($functions.Count -ne 1) { throw ("expected one Get-BridgeExtraArguments, got {0}" -f $functions.Count) }
    Invoke-Expression $functions[0].Extent.Text
    $resolvedFixture = (Resolve-Path -LiteralPath $fixture).Path
    $visionArgs = @(Get-BridgeExtraArguments -VisionRequested $true -VisionInputIdValue 'in-002' -InputFilePath $fixture -ConstraintsFilePath '')
    $expected = @('-Vision', '-VisionInputId', 'in-002', '-InputFile', $resolvedFixture)
    if ($visionArgs.Count -ne $expected.Count) { throw ("vision args count {0}, expected {1}" -f $visionArgs.Count, $expected.Count) }
    for ($i = 0; $i -lt $expected.Count; $i++) {
        if ([string]$visionArgs[$i] -ne [string]$expected[$i]) { throw ("arg[{0}]={1}, expected {2}" -f $i, $visionArgs[$i], $expected[$i]) }
    }
    $textArgs = @(Get-BridgeExtraArguments -VisionRequested $false -VisionInputIdValue '' -InputFilePath $fixture -ConstraintsFilePath '')
    if ($textArgs.Count -ne 2 -or $textArgs[0] -ne '-InputFile' -or $textArgs[1] -ne $resolvedFixture) { throw ('text args are not the legacy InputFile-only forwarding') }
    $projectText = Get-Content -LiteralPath $projectPath -Raw -Encoding UTF8
    if (-not $projectText.Contains("`$health.version -eq '1.2.1'")) { throw 'project health version is not 1.2.1' }
    if (-not $projectText.Contains('Get-BridgeExtraArguments -VisionRequested ([bool]$Vision)')) { throw 'project does not call the pure argument helper' }
    Add-TestResult 'project_wrapper_forwards_vision_arguments_isolated' 'passed' 'AST-extracted real helper returns [-Vision,-VisionInputId,in-002,-InputFile,path] only when requested; legacy text args unchanged; version gate 1.2.1'
} catch {
    Add-TestResult 'project_wrapper_forwards_vision_arguments_isolated' 'failed' $_.Exception.Message
    $failed = $true
}
$resultsDir = Join-Path $Root 'tests/results'
[void][IO.Directory]::CreateDirectory($resultsDir)
$report = [ordered]@{ tests = $results.ToArray() }
$outPath = Join-Path $resultsDir 'powershell-static-results.json'
[IO.File]::WriteAllText($outPath, ($report | ConvertTo-Json -Depth 8), (New-Object System.Text.UTF8Encoding($false)))
if ($failed) { exit 1 }
exit 0
