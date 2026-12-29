# Повтор опыта на отдельной копии

[Итог и файлы](README.md) · Из папки `creature-design/bellows01`. Нужны Blender 5.2.1, Python 3.12 с NumPy, OpenCV, Pillow, FFmpeg с libx264 и шрифты Segoe UI и Georgia. Съёмка проверена с Cycles и OptiX, в том числе с удалением шума OptiX. На другой видеокарте сначала проверить устройство и денойзер. [Capture01](../../../tools/capture01/README.md) подключается из этого же дерева проекта. Не писать в старую выдачу. В PowerShell задать переменные окружения для новой папки, программ и исходного PNG варианта Б.

~~~powershell
$w=$env:M6_OUTPUT
$ref=$env:M6_ART
$py=$env:M6_PYTHON
$b=$env:M6_BLENDER
if (!$w -or !$ref -or !$py -or !$b -or (Test-Path -LiteralPath $w)) { throw 'Set M6_OUTPUT (fresh), M6_ART, M6_PYTHON, M6_BLENDER' }
New-Item -ItemType Directory -Path $w -ErrorAction Stop
$base=@('-b','--factory-startup','--disable-autoexec','-t','6')
$run=@('--python-exit-code','1','--python')
$cfg=@('--p0','7','--p1','44','--p2','2','--selfgap','.002','--gravity','.06','--elastic','21','--bend','2.8','--mass','.04','--stroke','.136','--cap','1','--pre','.065','--grow','.155','--shrink','.117','--rails','7','--spacing','3','--reach','.78','--indent','.026','--rad','.179')
& $b @base @run cloth.py -- $w P17 @cfg --emit 1
& $b @base @run cloth.py -- $w NoPressure @cfg --no_pressure 1
& $b @base "$w/P17/Pressure-driver.blend" @run replay.py -- $w P17
& $b @base @run inspect_runs.py -- $w A P17
& $b @base @run build.py -- $w P17 Art03 preview
& $b @base @run compact.py -- $w P17 Art03
& $b @base @run compact.py -- $w P17 Art03 release
$file="$w/Art03/Bellows.blend"
& $b @base $file @run audit.py -- $w P17 2
& $b @base $file @run audit.py -- $w P17 2 half
~~~

Проверить код завершения каждой операции, состояние решателя, контрольные рендеры и оба протокола пересечений перед длинным проходом. Параметры P17 хранятся в `settings.json`. Изменения в решателе, числе потоков или сетке требуют повторной проверки. Для имён, содержащих кириллицу, передавать пути отдельными аргументами.

~~~powershell
& $b @base $file @run shoot.py -- $w front --samples 28
& $b @base $file @run shoot.py -- $w between --samples 28 --frames 120 224 --half
& $b @base $file @run shoot.py -- $w compressed --compact --samples 18
& $py -I -B -X utf8 film.py "$w/Art03/front" "$w/Review" $ref scale
& $py -I -B -X utf8 film.py "$w/Art03/front" "$w/Review" $ref folds
& $py -I -B -X utf8 pack.py "$w/Art03" "$w/Player" $ref
ffmpeg -v error -n -i "$w/Review/Bellows-scale.mp4" -t 4.5 -filter_complex "[0:v]fps=25,crop=872:390:998:126,split[x][y];[x]palettegen=stats_mode=diff:max_colors=224[p];[y][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle" -loop 0 "$w/Review/Bellows-200.gif"
& $py -I -B -X utf8 delivery.py $w
node viewer-test.cjs "$w/Player"
~~~

В последней строке нужен Node.js с `PW_CORE` до пакета playwright-core и `CHR_BIN` до Chrome. Для обычного просмотра открыть локальную страницу без сервера. Полная запись и компактная сцена читаются без доступа к Python. Внешний кеш симуляции им не требуется.
