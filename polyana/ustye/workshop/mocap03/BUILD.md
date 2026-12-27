# Повтор локальной пробы

На ПК автора открыть C:/Polyana/Dolya/qa/MoCap03/index.html. В каталоге weights/split_files уже лежат пять проверенных файлов, 22 711 946 255 байт. Обычный профиль ComfyUI их не сканирует. Для нового локального дубля из общей ветки «Сенешаля» в PowerShell 7 можно вызвать

~~~powershell
$s='polyana/ustye/workshop/mocap03'
pwsh -NoProfile -File "$s/local.ps1" -Model fun -Angle 30 -Front 10 -Seed 301278
~~~

Получатся два прохода с одинаковыми настройками, разными управляющими кадрами. В runs откроется отдельный каталог с отметкой времени. Файлы forward.npz и back.npz содержат все кадры в BGR, PNG — первый, средний и последний. metrics.json содержит текст, зерно и счётчики Torch. В каждой паре файлов *-score.json краткие результаты, *-read.npz хранит предсказания. Просмотрщик показывает фиксированную серию, новые дубли не подмешиваются автоматически.

Запускать отдельно от тяжёлой работы на GPU. В этом опыте RTX 5070 Ti 16 ГБ, 32 ГБ ОЗУ, драйвер 621.47. Для полной модели Fun при загрузке на короткое время оставалось меньше 2 ГБ свободной ОЗУ. Для измерения скорости следом за первым дублем генерируется второй без повторной загрузки модели. Холодный запуск читает контрольные суммы всех весов, загружает кодировщик текста с последующей выгрузкой и включает прогрев библиотек. Установленная ComfyUI 0.49.1, Torch 2.12.1+cu130, вызовы штатных узлов в отдельном процессе. Не требуются сервер и пользовательские узлы. Данные не отправляются за пределы ПК.

## Воспроизвести на отдельной папке

Рабочая установка ComfyUI с её собственным Python и локальные материалы [MoCap02](../mocap02/BUILD.md) обязательны. Используются только нейтральная геометрия, цвета, растеризатор, уже обученный распознаватель и калибровка. Нужен также ffmpeg. В репозитории нет ассетов, весов и роликов. Загрузка пяти публичных файлов нужна только при установке в новую папку. Скрипт проверяет SHA-256 по зафиксированным ревизиям. Нужна команда hf. Для повтора одной модели предусмотрены -Model vace и -Model fun.

~~~powershell
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$s='polyana/ustye/workshop/mocap03'
$old='C:/Polyana/Dolya/qa/MoCap02'
$r='C:/Polyana/Dolya/qa/MoCap03Replay'
$cc="$env:LOCALAPPDATA/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI"
$python="$cc/.venv/Scripts/python.exe"
$reader="$old/.venv/Scripts/python.exe"
if (Test-Path $r) {throw 'Нужна новая папка'}
pwsh -NoProfile -File "$s/install.ps1" -Root $r
& $python -I -B -X utf8 "$s/runtime.py" $r $cc
& $reader -I -B -X utf8 "$s/guide.py" $r $old
& $reader -I -B -X utf8 "$s/guide.py" $r $old 30
& $reader -I -B -X utf8 "$s/guide.py" $r $old 30 10
& $reader -I -B -X utf8 "$s/baseline.py" $r $old
function Invoke-DolyaTake([string]$Tag,[string[]]$Params){
    & $python -I -B -X utf8 "$s/render.py" $r $cc $Tag @Params
    if ($LASTEXITCODE -ne 0) {throw "Ошибка $Tag"}
}
Invoke-DolyaTake probe @('--cases','forward','--stride','4','--steps','7')
Invoke-DolyaTake funprobe @('--fun','--cases','forward','--stride','4','--steps','7')
Invoke-DolyaTake vace-codec @('--codec')
Invoke-DolyaTake fun-codec @('--codec','--fun')
Invoke-DolyaTake vace @()
Invoke-DolyaTake pin @('--control','pin')
Invoke-DolyaTake keys @('--control','keys')
Invoke-DolyaTake vace-five-301277-20261227-154712764 @('--control','five')
Invoke-DolyaTake fun @('--fun')
Invoke-DolyaTake fun30 @('--fun','--angle','30')
Invoke-DolyaTake start30 @('--fun','--angle','30','--start')
Invoke-DolyaTake spread @('--fun','--angle','30','--front','10')
Invoke-DolyaTake repeat @('--fun','--angle','30','--front','10','--seed','301278')
$tags=@((Get-Content "$s/review.json" -Raw | ConvertFrom-Json).trials | ForEach-Object {$_[0]})
& $reader -I -B -X utf8 "$s/assess.py" $r $old @tags input30 input30x10
& $reader -I -B -X utf8 "$s/check_views.py" $r @tags input30 input30x10
& $reader -I -B -X utf8 "$s/refit.py" $r $old
$src=@{Hound='HoundRun01/v01';Matron='Borzye01/v02/Matron';Flanker='Borzye01/v02/Flanker'}
$snap='polyana/codex-skills/packages/character-experiment/scripts/snapshot.py'
$bl='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
foreach ($v in 'DI-0001@v11','DI-0002@v09','DI-0003@v03') {
    python -I -B -X utf8 polyana/ustye/library/library.py verify $v
}
foreach ($id in 'Hound','Matron','Flanker') {
    $from='C:/Polyana/Dolya/art/'+$src[$id]
    $dest="$r/family/$id"
    New-Item -ItemType Directory -Path $dest | Out-Null
    python -I -B -X utf8 $snap record $from "$dest.baseline.json" "$id.blend" motion.json
    Copy-Item "$from/$id.blend","$from/motion.json" $dest
    python -I -B -X utf8 $snap copy $dest "$dest.baseline.json"
    & $bl -b --factory-startup --disable-autoexec "$dest/$id.blend" --python-exit-code 1 --python C:/Polyana/Tools/Seneschal/blend_paths.py
    & $bl -b --factory-startup --disable-autoexec "$dest/$id.blend" --python-exit-code 1 --python "$s/family_extract.py" -- $old
    python -I -B -X utf8 $snap verify $from "$dest.baseline.json"
}
& $reader -I -B -X utf8 "$s/family.py" $r $old
& $reader -I -B -X utf8 "$s/family_fit.py" $r $old --check
& $reader -I -B -X utf8 "$s/family_fit.py" $r $old
& $reader -I -B -X utf8 "$s/present.py" $r --movie
& $reader -I -B -X utf8 "$s/validate.py" $r $old
~~~

Для проверки управления при наличии Chrome задать CHR_BIN и PW_CORE и выполнить `node "$s/test_viewer.cjs" "$r/index.html"`. Проверьте числа нового прогона перед использованием подписей. Текст review.json и выводы отчёта относятся к данной машине. Равенство зерна не гарантирует совпадения результата на другой версии Torch или драйвера.
