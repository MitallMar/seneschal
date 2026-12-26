param([string]$Art='C:/Polyana/Dolya/art/Hammer01')
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath $Art).Path
$content=Get-Content -LiteralPath "$root/catalog.json" -Raw -Encoding utf8
$source=Get-Content -LiteralPath "$PSScriptRoot/field.html" -Raw -Encoding utf8
if(!$source.Contains('CATALOG_JSON') -or $content.Contains('</')){throw 'Check catalogue'}
[IO.File]::WriteAllText("$root/field.html",$source.Replace('CATALOG_JSON',$content),[Text.UTF8Encoding]::new($false))
$exe=python -I -B -X utf8 -c "import sys,pathlib;print(pathlib.Path(sys.executable).with_name('pythonw.exe'))"
if(!(Test-Path -LiteralPath $exe -PathType Leaf)){throw 'Missing Python window launcher'}
$ws=New-Object -ComObject WScript.Shell
$link=$ws.CreateShortcut("$root/Конструктор молотов.lnk")
$link.TargetPath=$exe
$link.Arguments='-I -B -X utf8 "'+$root+'\source\constructor.pyw"'
$link.WorkingDirectory=$root
$link.Description='Молоты Устья · параметрический конструктор'
$link.Save()
$check=$ws.CreateShortcut("$root/Конструктор молотов.lnk")
if($check.TargetPath -ne $exe -or $check.Arguments -ne $link.Arguments){throw 'Shortcut failed'}
python -I -B -X utf8 "$root/source/constructor.pyw" --test 'C:/Polyana/_work/Ustye/Hammer01/panel-test'
if($LASTEXITCODE){throw 'Constructor failed'}
