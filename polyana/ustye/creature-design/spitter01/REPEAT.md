# Повтор сборки на копии

[Итог Spitter01](README.md) · PowerShell 7 из этой папки. В `M6_ROOT` передать новый выходной каталог рядом с `Bellows01` и `Design02`, в `M6_PYTHON` путь к Python 3.12 с NumPy, SciPy, Pillow и OpenCV, в `M6_BLENDER` Blender 5.2.1 LTS, в `M6_GODOT` консольный Godot 4.8 с файлом `_sc_`. Для фильмов нужны FFmpeg и ffprobe, Segoe UI и Georgia. Съёмка проверена на Windows с OptiX и OpenGL. Тесты работают на новом изолированном проекте, запускают Godot с аудиодрайвером Dummy. Для просмотра готовой работы повтор не нужен.

## Основа и контроль

Нужны исходный [расчёт](../bellows01/REPEAT.md) `Bellows01/P17/solution.npz` с SHA-256 `322dd9c8360a07fee176a4bb15310ad7501666aeaf1d33f2aa0473bf81e72c17` и родственные исходники [Bellows01](../bellows01/sac.py). В готовых файлах Blender и GLB все выбранные формы уже внутри. Новый расчёт с другим отпечатком считать новой пробой, сравнить прежде, чем менять привязку. Текстуры получаются программно в UV, сторонние изображения для окраски не используются. Каждый этап запускать после нулевого кода выхода предыдущего и сверки его протокола. Не запускать одновременно сборку и читателя её неполных выходов.

~~~powershell
$w=$env:M6_ROOT
$bl=$env:M6_BLENDER
$gd=$env:M6_GODOT
$py=$env:M6_PYTHON
if (!$w -or !$gd -or !$bl -or !$py -or (Test-Path -LiteralPath $w)) {throw 'Use a fresh output folder'}
New-Item -ItemType Directory -Path $w -ErrorAction Stop
$base=@('-b','--factory-startup','--disable-autoexec','-t','7')
$run=@('--python-exit-code','1','--python')
& $bl @base @run pilot.py -- $w Block
& $bl @base @run light.py -- $w Clay
& $bl @base @run check.py -- $w Sweep
& $py -I -B -X utf8 paint.py $w Maps02
& $py -I -B -X utf8 paint.py $w MapsLite lite
& $bl @base @run finish.py -- $w Proof Maps02
~~~

Проверить сгиб шеи, просвет над мешком при поворотах, зазор у края накладок и положение опор. В `Sweep/contacts.json` проверить каждое поле errors, контроль со сдвигом мешка должен дать пересечение.

## Две сетки и реальный импорт

~~~powershell
& $bl @base @run finish.py -- $w Pack03 Maps02 master
& $bl @base @run finish.py -- $w Lite02 MapsLite master lite
foreach ($tag in 'Pack03','Lite02'){
    & $bl @base "$w/$tag/Spitter.blend" @run check.py -- $w $tag master
    & $py -I -B -X utf8 port.py $w $gd $tag import
    & $py -I -B -X utf8 readback.py $w $tag
    & $py -I -B -X utf8 plate.py $w $gd $tag locked Native
}
& $bl @base "$w/Pack03/Spitter.blend" @run source.py -- $w Master
& $bl @base "$w/Lite02/Spitter.blend" @run source.py -- $w GameRig
& $py -I -B -X utf8 compare.py $w Final
~~~

Для дополнительной проверки на половинах интервалов вызвать Blender с флагами из примера, открытым файлом Master или GameRig и аргументами `--python between.py -- "$w/Final" имя_проверки`. Сопоставить две пары хешей в source.json. Проверить подключённые карты и число дорожек в lab/imported.json, все поля контактов и сравнение в lab/accepted.json. В `plate.gd` параметры locked относятся к этой версии. Для другой геометрии сначала запустить small в новую папку и измерить высоту заново.

## Сцена и фильмы

~~~powershell
& $py -I -B -X utf8 stage.py $w $gd Stage02 Lite02 Control smoke
& $py -I -B -X utf8 stage.py $w $gd Stage02 Lite02 Game native
& $py -I -B -X utf8 stage.py $w $gd Stage02 Lite02 Sequence story
& $py -I -B -X utf8 cut.py $w native
& $py -I -B -X utf8 cut.py $w story
& $bl @base "$w/Pack03/Spitter.blend" @run reel.py -- $w Bones
& $py -I -B -X utf8 diagram.py $w Final
& $py -I -B -X utf8 launch.py $w $gd Play
~~~

Для отдельной проверки архива распаковать `Final/Stage.zip` в новую папку. В папке Spitter выполнить импорт с `--audio-driver Dummy --headless --import`, затем запустить `--audio-driver Dummy --script res://test_ui.gd`. Проверить код выхода и строку CONTROLS OK. В рабочей проверке папка проекта называется `ZipTest/stage`, вывод второго запуска `ZipTest/playback.out`. Для этого подходит вспомогательная функция engine в [Workshop01](../../workshop/engine.py). Снимки и их файлы с матрицами камер (.frame.json) хранить парами.

`release.py` без каталога art собирает отчёт и метки действия. С добавочным каталогом он готовит новый комплект файлов и черновик регистрации для этой конкретной выдачи. Не применять к уже существующей версии и не запускать ради просмотра. Смена основной версии остаётся отдельным решением в [DI](../../library/README.md).
