# Воспроизведение MoCap01

[Результаты](README.md) · [Протокол Кинематики 02](../kinematics/pilot/README.md)

Для просмотра готового опыта на исходном ПК достаточно открыть ярлык «Гончая — MoCap01» в `C:/Polyana/Dolya/qa/MoCap01`. Рядом находится автономная сводка index.html. Ярлык ведёт в отдельный переносной Godot. Во время просмотра не нужны Blender, Python, сеть или модель распознавания.

Для новой серии ниже используется отдельная пустая папка. Запускать в PowerShell 7 из корня «Сенешаля». Версии при проверке — Windows, CPython 3.12.10, Blender 5.2.1, Godot 4.8 stable 6b1d9928d, Torch 2.16.0 CPU. Графический просмотр проверялся в Forward+ на RTX 5070 Ti. Нужен **локальный архив** HoundTurn02 с исходниками, бинарными измерениями 50-trials, каталогом review и переносным движком. В открытом репозитории этих тяжёлых файлов нет.

## Подготовка

~~~powershell
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$m='polyana/ustye/workshop/mocap01'
$r='C:/Polyana/Dolya/qa/MoCap01Replay'
$p='C:/Polyana/Dolya/art/HoundTurn02'
$bl='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$snap='polyana/codex-skills/packages/character-experiment/scripts/snapshot.py'
if (Test-Path -LiteralPath $r) {throw 'Нужна новая папка'}
python -I -B -X utf8 polyana/ustye/library/library.py verify DI-0001@v10
New-Item -ItemType Directory -Path $r,"$r/original","$r/vendor","$r/logs","$r/trials" | Out-Null
python -I -B -X utf8 $snap record "$p/v02" "$r/baseline.json" Hound.glb Hound.blend motion.json
Copy-Item "$p/v02/Hound.glb","$p/v02/Hound.blend","$p/v02/motion.json" "$r/original/"
python -I -B -X utf8 $snap copy "$r/original" "$r/baseline.json"
$env:GIT_LFS_SKIP_SMUDGE='1'
$v="$r/vendor/video2rig"
git clone --no-checkout https://github.com/canitcode/video2rig.git $v
git -C $v checkout --detach 2b94937fb532942ad8c54958d4263fcbf87d44da
uv venv --python 3.12 "$r/.venv"
$py="$r/.venv/Scripts/python.exe"
uv pip install --python $py --only-binary :all: -r "$m/requirements.txt"
uv pip install --python $py --only-binary :all: torch==2.16.0+cpu --index-url https://download.pytorch.org/whl/cpu
& $bl -b --factory-startup --disable-autoexec "$r/original/Hound.blend" --python-exit-code 1 --python "$m/prepare.py"
~~~

В основной серии применена точная версия [Video2Rig](https://github.com/canitcode/video2rig/tree/2b94937fb532942ad8c54958d4263fcbf87d44da). Исходники стороннего проекта, движок и модели в этот каталог не копируются при публикации. Проверить внешний код и условия перед повторным применением. Экспортёр upstream запускается в фоновом Blender на копии. Параметр disable-autoexec отключает автоматические сценарии файла сцены. Явно указанный Python выполняется.

## Расчёт

~~~powershell
function Invoke-MotionStage([string]$ScriptName,[string[]]$StageArgs) {
    & $py -I -B -X utf8 "$m/$ScriptName.py" $r @StageArgs
    if ($LASTEXITCODE -ne 0) {throw "Ошибка шага $ScriptName"}
}
Invoke-MotionStage stock @('--record')
Invoke-MotionStage stock @('--cases','clean/run','clean/alert')
Invoke-MotionStage batch @('4')
Invoke-MotionStage reconstruct @()
Invoke-MotionStage repeats @()
Invoke-MotionStage spin @()
Invoke-MotionStage stock @('--cases','clean/run','--label','repeat-stock')
Invoke-MotionStage reconstruct @('--cases','clean/run','noise3/strike','world/leapLeft90','--prefix','repeat-')
~~~

В batch число означает количество локальных процессов CPU. Наборы разделены по индексу, между процессами нет общей записи. В начале опыта были рассчитаны 129 случаев, ещё 8 парных контролей с шумными метками добавлены отдельным вызовом. В актуальном перечне сразу 137. На том же входе batch пропускает готовые решения с совпадающими SHA-256 наблюдений. После изменения алгоритма нужна новая серия.

## Стенд и измерения

~~~powershell
Invoke-MotionStage engine @('import','--archive',$p)
Invoke-MotionStage engine @('head','inspect')
Invoke-MotionStage pack @()
Invoke-MotionStage engine @('head','sample')
$dump=(Get-ChildItem "$r/logs" -Directory -Filter '*head-sample' | Sort-Object Name | Select-Object -Last 1).FullName
Invoke-MotionStage evaluate @($p,$dump)
Invoke-MotionStage ui_data @()
Invoke-MotionStage summary @($p)
Invoke-MotionStage test_lab @($p)
Invoke-MotionStage engine @('smoke')
Invoke-MotionStage engine @('window','drive','--size','1920x1080')
Invoke-MotionStage engine @('window','drive','--size','1280x720')
Invoke-MotionStage engine @('window','drive','--size','1440x810')
$ui=(Get-ChildItem "$r/logs" -Directory -Filter '*window-drive' | Sort-Object Name | Select-Object -Last 1).FullName
Invoke-MotionStage guide @($ui)
& "$m/shortcut.ps1" -Root $r
python -I -B -X utf8 $snap verify "$p/v02" "$r/baseline.json"
~~~

При первом импорте engine.py проверяет контрольную сумму профиля `40-stage/Stand/Hound/Hound.glb.import`. В отдельном проекте сохраняются 60 Гц и все дорожки. При первой сборке Stand основной сценарий требует готовых данных, поэтому запуск самой сцены идёт после этапа ui_data. Все запуски с `--audio-driver Dummy`. Оконные проверки отправляют события только во viewport своего проекта. В каждом каталоге запуска есть process.json, журнал движка и оба потока. Ненулевой код, ошибка, предупреждение движка, непустой stderr или отсутствие итоговой строки проверки требуют разбора.

Отдельно можно проверить сводку командой `node "$m/test_guide.cjs" "$r/index.html"`. Нужны playwright-core и установленный Chrome, расположение которых передаётся через PW_CORE и CHR_BIN. При проверке открывается только локальная страница.

## Что оставить для продолжения

| Каталог в папке опыта | Назначение |
|---|---|
| original, fixture, truth | Три исходных файла, нейтральная копия с таблицей имён, контрольные матрицы Blender |
| obs | Отдельный NPZ для каждой пары условия и клипа. uv в пикселях панели, conf, имена видов, 2×3 матрицы A, смещения b, описание точек, секунды, признак мировой системы |
| stock, raw, filtered, kin, lock, plate | Результаты до Godot, абсолютные ориентации G и начала звеньев P в метрах. Встроенный хеш одного входа для всех расчётов |
| Stand, godot | Переносной проект с исходным GLB и двоичными локальными дорожками. В data/index.json есть порядок костей и смещения в байтах. Блок на ключ — 32 записи по семь float32, локальная позиция XYZ и кватернион XYZW |
| measure | Полные временные ряды по каждой методике. coverage.json содержит путь к актуальному дампу и контрольную сумму. Расчёт на новой сетке требует другого входа и проверки области |
| trials | cases.csv, results.json, intervals.json, handoff.jsonl, повторные опыты, проверка поворота и стыков |
| logs | Доказательства запуска, контрольные кадры и skin.bin с матрицами реального проигрывателя. Для галереи нужны PNG из каталога, с которым запущен guide.py |

Изменять готовую папку для опыта другой версии не следует. Обратный путь к рабочим материалам — исходная DI-0001@v10, её веса, архив HoundTurn02 и предыдущая методика сохранены в исходном виде.
