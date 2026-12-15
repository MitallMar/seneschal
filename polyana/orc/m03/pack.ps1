# Run in the directory containing the frames and anim folders.
$ErrorActionPreference = 'Stop'
if ((Get-ChildItem -LiteralPath anim -Filter '*.png').Count -ne 145) { throw 'Expected 145 rendered frames' }
ffmpeg -v error -n -framerate 24 -i "anim/%04d.png" -vf "tpad=start_mode=clone:start_duration=0.65:stop_mode=clone:stop_duration=1.0,format=yuv420p" -c:v libx264 -preset fast -crf 15 -movflags +faststart M03_Morph.mp4
if ($LASTEXITCODE) {throw 'Encoding failed'}
Copy-Item "$PSScriptRoot/compare.html" . -Force
python "$PSScriptRoot/proof.py"
if ($LASTEXITCODE) {throw 'Review failed'}
