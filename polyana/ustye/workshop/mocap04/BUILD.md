# Повтор в отдельной лаборатории

27.12.2026 · [Условия](PROTOCOL.md) · [Схемы](METHODS.md) · [Итог](README.md)

Для просмотра готовой работы на исходном ПК открыть C:/Polyana/Dolya/qa/MoCap04/index.html или Косоходы.mp4. Пересборка не требуется. Нужен браузер с WebGL 2. Сеть и внешние серверы при просмотре не используются.

Для расчёта нужны локальные ассеты «Доли», Blender 5.2.1, [переносной Godot 4.8](../README.md), Python и растеризатор [MoCap02](../mocap02/BUILD.md), локальные [веса MoCap03](../mocap03/BUILD.md), штатный ComfyUI с его Python, ffmpeg, Node и playwright-core. Все файлы тяжёлых зависимостей остаются на ПК. Перенос на чистую машину требует установки этих зависимостей и разрешённого доступа к моделям. Опыт не даёт прав на выпуск. Без старых клипов Гончей и без их распознавателя можно обойтись. Требуются проверенный vendor/video2rig, dinov2-small, bin/raster.dll и .venv из MoCap02. Новую папку прогона создавать рядом с MoCap03. На другой машине менять локальный путь OLD в crab.py до начала опыта. В течение прогона не менять код профиля.

PowerShell 7 из корня общей ветки. Эти команды рассчитаны на **новую** папку. Для просмотра прежней выдачи их не выполнять.

~~~powershell
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$s='polyana/ustye/workshop/mocap04'
$q='C:/Polyana/Dolya/qa'
$d="$q/MoCap04Replay"
$py="$q/MoCap02/.venv/Scripts/python.exe"
$b='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$env:HF_HOME="$d/hf"
$env:HF_HUB_OFFLINE='1'
$env:HF_HUB_DISABLE_TELEMETRY='1'
$env:USE_HUB_KERNELS='NO'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
function Invoke-CrabCheck([string]$Job,[string[]]$Params=@()){
    & $py -I -B -X utf8 -u "$s/$Job.py" $d @Params
}
pwsh -NoProfile -File "$s/prepare.ps1" -Root $d
foreach($name in 'neutral','vault'){
    foreach($k in 'F01','F03','K01'){
        $m=(Get-ChildItem "$d/source/$k" -Recurse -Filter "*.blend").FullName
        & $b -b --factory-startup --disable-autoexec $m --python-exit-code 1 --python "$s/$name.py" -- $d $k
    }
}
Invoke-CrabCheck synth @('poses','smoke')
Invoke-CrabCheck guard @('smoke')
Invoke-CrabCheck synth @('expose','smoke')
Invoke-CrabCheck reader @('--smoke')
Invoke-CrabCheck gltf
Invoke-CrabCheck import04
Invoke-CrabCheck checks
Invoke-CrabCheck challenge
Invoke-CrabCheck synth @('poses','valid','check','train')
Invoke-CrabCheck guard @('valid','check','train')
Invoke-CrabCheck synth @('expose','valid','check','train')
Invoke-CrabCheck reader
foreach($job in 'capture','readfilm','solve','score','release','audit'){
    Invoke-CrabCheck $job
}
& $b -b --factory-startup --disable-autoexec --python-exit-code 1 --python "$s/contact.py" -- $d series
Invoke-CrabCheck field
~~~

Проверить нулевые missing и manual у всех трёх моделей. Проверить окончание TRAIN_OK и независимый контроль в network/check.json. Веса и порог закрепляет network/lock.json. Протоколы разбиения в logs/guard.json, фильмы и ответы хранятся отдельно. solve не открывает vault. При прерывании после полного сохранения отдельных клипов он сверяет их хеши и пропускает готовые. Перезапускать при неизменных входах и коде. Перед оценкой сверить FROZEN 80. Для проверки выхода движка искать MOCAP04 OK и нулевой код при пустом stderr. В каталоге engine остаются файл плана, потоки и реальные результаты импорта. В project.godot и во всех вызовах движка включён Dummy. Проверку стыков считать по доступным переходам, засаду запускать отдельно, как на прежнем стенде. Сверить ожидаемые 74 клипа с учётом всех способов, 67 стыков и 240 снимков. Сохранённая серия снята на этой машине, микроскопические расхождения рендера и времени на другом оборудовании допустимы.

## После вскрытия

После сохранения базовой серии проверить дополнение декодера и кандидаты для поджатых ног. Рабочий распознаватель остаётся неизменным. Вторая съёмка объединяет кадры исходника, первого и исправленного вариантов. По результату проверить совпадение камер, 360 изображений в field/frames с префиксом locked-, 13 клипов и 12 стыков в metrics/final. Два производных контрольных случая в counter используют только диагностические копии. Команды не открывают проект игры.

~~~powershell
Invoke-CrabCheck extra_poses
Invoke-CrabCheck adapt @('--train','--edges')
Invoke-CrabCheck rescue
Invoke-CrabCheck finish
& $b -b --factory-startup --disable-autoexec --python-exit-code 1 --python "$s/contact.py" -- $d final
Invoke-CrabCheck field @('--final')
Invoke-CrabCheck counter @('--render')
~~~

## Управляемое видео

Отдельный процесс, на время исполнения без других тяжёлых задач GPU. Для исходного опыта 16 ГБ видеопамяти и 32 ГБ ОЗУ. Проверка сначала на укороченной пробе. Скрипт открывает установленные узлы без сервера в отдельном каталоге wan/runtime. SHA-256 весов совпадают с MoCap03. Явно запрещены загрузки HF и пользовательские узлы. Ничего не устанавливать в основной профиль. Используются три локальных файла из пяти.

~~~powershell
$cc="$env:LOCALAPPDATA/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI"
$cp="$cc/.venv/Scripts/python.exe"
Invoke-CrabCheck gesture
& $b -b --factory-startup --disable-autoexec --python-exit-code 1 --python "$s/contact.py" -- $d guide
& $cp -I -B -X utf8 -u "$s/wan.py" $d $cc codec --modes codec
Invoke-CrabCheck evaluate_wan @('clean','codec')
& $cp -I -B -X utf8 -u "$s/wan.py" $d $cc probe --stride 4 --steps 7 --modes edge --cases out
& $cp -I -B -X utf8 -u "$s/wan.py" $d $cc main --modes edge five five_rgb
& $cp -I -B -X utf8 -u "$s/wan.py" $d $cc anchor --modes fixed
& $cp -I -B -X utf8 -u "$s/wan.py" $d $cc repeat --seed 403272 --modes edge five
Invoke-CrabCheck evaluate_wan @('clean','codec','main','anchor','repeat')
Invoke-CrabCheck five
& $b -b --factory-startup --disable-autoexec --python-exit-code 1 --python "$s/contact.py" -- $d five
~~~

Смотреть входы в wan/guide, реальные фильмы и память CUDA в wan/runs, покадровое чтение в wan/read. Расчёт с пятью позами отдельно в wan/five. Контроль без разделения на камеры не заменяет проверку по каждому ракурсу. Набор нейтралей и параметры эксперимента опубликованы как код. Веса, исходные ассеты и производные GLB в Git не входят.

## Сборка показа

~~~powershell
Invoke-CrabCheck present @('assets','tables','clips','five','eyes','page')
$env:PW_CORE=(Get-ChildItem "$env:LOCALAPPDATA/npm-cache/_npx" -Recurse -Filter 'playwright-core' -Directory | Select-Object -First 1).FullName
$env:CHR_BIN='C:/Program Files/Google/Chrome/Application/chrome.exe'
node "$s/movie.cjs" $d --preview
node "$s/movie.cjs" $d
node "$s/test_viewer.cjs" $d
ffmpeg -v error -xerror -i "$d/Косоходы.mp4" -f null -
Invoke-CrabCheck validate
pwsh -NoProfile -File "$s/prepare.ps1" -Root $d -Verify
~~~

При ином расположении задать PW_CORE и CHR_BIN по установленным программам. Тест использует автономное окно Chrome без звука. Проверяет декодирование, реальные действия в браузере, шаг 1/120, перемотку, три режима, ссылки, шесть ширин и отсутствие запросов наружу. При смене модели или состава клипов пересмотреть подписи ролика, кнопки и исходные условия. Для новой серии не подменять зафиксированные итоги в отчёте автоматически.
