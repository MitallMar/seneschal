# Автономный просмотр двух доверенных Markdown-файлов. PowerShell 7.
[CmdletBinding()]
param(
    [string]$OutFile = (Join-Path $PWD.Path 'Аудит геймдизайна.html'),
    [switch]$Replace
)
$ErrorActionPreference = 'Stop'
$target = [IO.Path]::GetFullPath($OutFile, $PWD.Path)
$stamp = '<meta name="ustye-reader" content="gdd-audit-01">'
if ([IO.Path]::GetExtension($target) -ne '.html') { throw 'Нужен файл .html' }
if (Test-Path -LiteralPath $target) {
    if (!$Replace -or ![IO.File]::ReadAllText($target).Contains($stamp)) {
        throw 'Для прежнего просмотра укажите -Replace. Для другого файла выберите новое имя.'
    }
}
$repo = 'https://github.com/MitallMar/seneschal/blob/codex/anna-c1/polyana/ustye/'
$base = 'https://github.com/MitallMar/seneschal/blob/4723ffdc10f8185387961d8e1693e3ae2dd50943/polyana/ustye/'

function Read-UstyeAuditText([string]$RelativePath) {
    return [IO.File]::ReadAllText((Join-Path $PSScriptRoot $RelativePath)).Replace("`r`n", "`n")
}

function Get-UstyeAuditDigest([string]$Text) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $raw = $sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($Text))
        return ([BitConverter]::ToString($raw)).Replace('-', '').ToLowerInvariant()
    } finally { $sha.Dispose() }
}

function Convert-UstyeAuditText([string]$Text, [switch]$Source) {
    $html = (ConvertFrom-Markdown -InputObject $Text).Html
    # Явные постоянные метки имеют приоритет над автоматическими id заголовков Markdig.
    $html = $html -replace '<(h[1-6]) id="[^"]*">', '<$1>'
    $html = $html -replace '<p><a id="([^"]+)"></a></p>\s*<(h[1-6])>', '<$2 id="$1">'
    if ($Source) {
        $html = $html -replace ' id="([^"]+)"', ' id="src-$1"'
        $html = $html -replace 'href="#([^"]+)"', 'href="#src-$1"'
        $html = $html -replace '<h1>', '<h1 id="src-gdd">'
    } else {
        $html = $html -replace 'href="GDD\.md#([^"]+)"', 'href="#src-$1"'
        $html = $html -replace 'href="GDD\.md"', 'href="#src-gdd"'
    }
    # Относительные ссылки недоступны из папки выдачи. Первичные отчёты закреплены по версии.
    $html = [regex]::Replace($html, 'href="(?!#|https://)([^"]+)"', {
        param($m)
        $path = $m.Groups[1].Value
        $prefix = if ($path -match '^(README\.md|audit/|render-gdd-audit\.ps1)') { $repo } else { $base }
        return 'href="' + $prefix + $path + '"'
    })
    return ($html -replace '<a href="(https://[^"]+)"', '<a target="_blank" rel="noopener noreferrer" href="$1"')
}

$audit = Read-UstyeAuditText 'GDD-AUDIT.md'
$source = Read-UstyeAuditText 'GDD.md'
$layout = Read-UstyeAuditText 'audit/gdd-reader.html.in'
$gddHash = Get-UstyeAuditDigest $source
if ($gddHash -ne '2e90c1c56c2f150296e4f8cf99fb53e1d22c3b079bea0c1ea14b4a74cfbf5dde') {
    throw 'Первичный GDD изменился. Для этой версии отчёта нужна редакция 01 из 4723ffdc.'
}
$body = Convert-UstyeAuditText $audit
$original = Convert-UstyeAuditText $source -Source
if ([regex]::Matches($body,' id="aud-\d\d"').Count -ne 45 -or
    [regex]::Matches($original,' id="src-g\d\d-\d\d"').Count -ne 119) {
    throw 'Не удалось распознать номера замечаний или решений.'
}
$result = $layout.Replace('__AUDIT_HASH__', (Get-UstyeAuditDigest $audit)).Replace('__GDD_HASH__', $gddHash)
$result = $result.Replace('<!--AUDIT-TEXT-->', $body).Replace('<!--GDD-TEXT-->', $original)
if (!$result.Contains($stamp) -or !$result.Contains(' id="aud-45"') -or !$result.Contains(' id="src-g12-15"')) {
    throw 'Проверка сборки не пройдена.'
}
$names = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
foreach ($item in [regex]::Matches($result, '<[a-zA-Z0-9]+\s[^>]*?\bid="([^"]+)"')) {
    if (!$names.Add($item.Groups[1].Value)) { throw "Повтор id $($item.Groups[1].Value)" }
}
foreach ($link in [regex]::Matches($result, '<a [^>]*?href="#([^"]+)"')) {
    if (!$names.Contains($link.Groups[1].Value)) { throw "Не найден переход $($link.Groups[1].Value)" }
}
[IO.File]::WriteAllText($target, $result, [Text.UTF8Encoding]::new($false))
Get-Item -LiteralPath $target | Select-Object FullName, Length, LastWriteTime
