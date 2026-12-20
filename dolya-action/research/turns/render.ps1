# PowerShell 7. Offline, trusted Markdown from this project only.
param([Parameter(Mandatory=$true)][string]$OutFile, [switch]$Replace)
$ErrorActionPreference='Stop'
$target=[IO.Path]::GetFullPath($OutFile,$PWD.Path)
if ([IO.Path]::GetExtension($target) -ne '.html' -or ($target -eq (Join-Path $PSScriptRoot 'reader.html'))) { throw 'Choose a separate HTML output path.' }
if ((Test-Path -LiteralPath $target) -and -not $Replace) { throw 'Output exists. Use -Replace for your own generated copy.' }
$doc=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'reader.html'))
$names=[ordered]@{'README'='overview';'GAMES'='games';'MAP'='map';'START'='early';'PROBE'='probe';'REVIEWS'='evidence';'CHECK'='check'}
$parts=[Text.StringBuilder]::new()
$site='https://github.com/MitallMar/seneschal/blob/'
$linkBase=$site+'codex/dolya-iskatelya/dolya-action/research/turns/'
$old=$site+'4b51c0932bede77b7793c81ccf7a585b54009e15/'
foreach($k in $names.Keys){
    $id=$names[$k]
    $page=(ConvertFrom-Markdown -LiteralPath (Join-Path $PSScriptRoot ($k+'.md'))).Html
    $page=$page -replace ' id="[^"]+"',''
    if ($k -ne 'README') {$page=$page -replace '(?s)(</h1>\s*)<p><a href="README.md">.+?</p>','$1'}
    foreach($key in $names.Keys){$page=$page.Replace('href="'+$key+'.md"','href="#'+$names[$key]+'"')}
    $page=$page.Replace('href="reviews.csv"','href="#reviews"')
    $page=$page.Replace('href="../../../','href="'+$old).Replace('href="../../','href="'+$old+'dolya-action/')
    foreach($name in 'verify.py','sample.py','render.ps1','reader.html'){$page=$page.Replace('href="'+$name+'"','href="'+$linkBase+$name+'"')}
    $page=$page.Replace('<a href="https:','<a rel="noopener noreferrer" target="_blank" href="https:')
    $page=$page.Replace('<table>','<div class="scroll" tabindex="0"><table>').Replace('</table>','</table></div>')
    [void]$parts.AppendLine('<article class="paper" id="'+$id+'">'+$page+'</article>')
}
$reviews=@(Import-Csv -Encoding utf8 -LiteralPath (Join-Path $PSScriptRoot 'reviews.csv')) | ConvertTo-Json -Compress -EscapeHandling EscapeHtml
$doc=$doc.Replace('<!--PAGES-->',$parts.ToString()).Replace('/*REVIEWS*/[]',$reviews)
[void][IO.Directory]::CreateDirectory((Split-Path -Parent $target))
[IO.File]::WriteAllText($target,$doc,[Text.UTF8Encoding]::new($false))
Get-Item -LiteralPath $target | Select-Object Name,Length
