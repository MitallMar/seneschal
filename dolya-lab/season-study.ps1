#requires -Version 7.0
param(
    [Parameter(Mandatory)][string]$Destination,
    [int[]]$Seeds=(81001..81060),
    [ValidateRange(1,6)][int]$Workers=2
)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath($Destination)
if ((Test-Path -LiteralPath $root) -and (Get-ChildItem -LiteralPath $root -Force)) {
    throw 'Choose an empty study directory'
}
if (!$Seeds.Count -or ($Seeds | Sort-Object -Unique).Count -ne $Seeds.Count) {throw 'Expected distinct seeds'}
$pack=Join-Path $root 'pack'
[IO.Directory]::CreateDirectory($pack) | Out-Null
& "$PSScriptRoot/layers.ps1" -Destination $root
$Seeds | Set-Content -Encoding utf8 -LiteralPath "$root/seeds.txt"
# Never replace a failed seed with a new one. Keep the error and refuse
# to publish an aggregate for a partial cohort.
$jobs=foreach ($s in $Seeds) {
    foreach ($depth in 6,5,4,3,7,8,9,10,1,2) {
        @{seed=$s;depth=$depth}
    }
}
$jobs | ForEach-Object -Parallel {
    $dir=$using:root
    $s=$_.seed
    $depth=$_.depth
    $file="$dir/$s-$depth"
    & "$dir/Strata.exe" --seed $s --depth $depth --year --out "$dir/pack" > "$file.jsonl" 2> "$file.err"
    if($LASTEXITCODE) {Write-Warning "Rejected $s/$depth"}
} -ThrottleLimit $Workers
foreach ($item in $jobs) {
    $name="$($item.seed)-$($item.depth)"
    if (!(Test-Path -LiteralPath "$pack/$name.lyr") -or (Get-Item -LiteralPath "$root/$name.err").Length) {
        throw "Incomplete series $name"
    }
}
& python -I -B -X utf8 "$PSScriptRoot/Strata/year.py" $pack "$root/roads.csv" --seeds $Seeds.Count --table "$root/study.json" | Tee-Object "$root/roads.log"
if ($LASTEXITCODE) {throw 'Route verification failed'}
& python -I -B -X utf8 "$PSScriptRoot/Strata/access.py" $pack | Tee-Object "$root/access.log"
if ($LASTEXITCODE) {throw 'Reachability failed'}
Write-Output "Study verified in $root"
