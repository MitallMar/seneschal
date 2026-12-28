# Повтор сборки на рабочем ПК

[Результат и границы](README.md) · [Мастерская](../library/README.md).

Задавать новые каталоги. Скрипты генерации пишут по выбранным путям, не запускать поверх выданных DI. Все команды из корня «Сенешаля» в PowerShell 7. После каждого шага сверять код возврата и прекращать сборку при ошибке.

## Входы и права

- Sculta 0.5.1 и Rootcause WASM из [Старого двора](../oldyard01/README.md). Параметрические задания остаются в Source/Bonded, Source/Strata и Kit/Rack.sculta. Привязка Blender в метрах, вверх +Z, дорога идёт в направлении +Y. Для Godot преобразование (x, z, −y).
- [Масштабная фигура](../library/catalog/DI-0052.json) DI-0052@E37_model01/equipped_lod, SHA-256 a86440a0a0bc47f6b6291dbd70bc271547dfe5832a7b317fba697c4fb1c5e75d. Копии в показе получили отдельные факелы, плащи и шлемы. Скрыты исходные мечи. Отряд не входит в геометрию основной локации.
- [Фактуры Poly Haven, CC0](../oldyard02/SOURCES.md). Sandstone Cracks — Rob Tuytel, Rusty Metal 03 — Amal Kumar, Rock Face 03 — Dario Barresi и Rico Cilliers, Dry Mud Field 001 — Rob Tuytel и Rico Cilliers. Источники и рабочие производные лежат в OldYard02/materials, C:/Seneshal/Assets/textures и C:/Seneshal/Castle/Bedzin textures. Оригинальные контрольные суммы применённых входов в Source/Quarry/maps.json. Оттенки, микроизнос и карты сгенерированы для сцены.
- Эскиз из текущего художественного опыта нужен как ориентир и не участвует в построении объёма. Для съёмки ролика живой движок загружает две GLB. Для звука взят оригинальный 24-секундный атмосферный фон, созданный в Sound. WAV сохранён в Source/Audio. Данные продолжения хранятся отдельно от публикации. Права на целый комплект проверять перед распространением.

## Геометрия и просмотр

~~~powershell
$ErrorActionPreference='Stop'
$root='polyana/ustye/outpost01'
$id=[guid]::NewGuid().ToString('N')
$r="C:/Polyana/_work/Ustye/Outpost-$id/Delivery"
$w="C:/Polyana/_work/Ustye/Outpost-$id/Workspace"
$old="C:/Polyana/Dolya/art/Outpost01"
$bl='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$god='C:/Deepseek/_tools/godot-4.8/Godot_v4.8-stable_win64_console.exe'
New-Item -ItemType Directory -Force "$r/Stand","$r/Models","$r/Views","$r/Source/Audio","$w/build","$w/qa","$w/views" | Out-Null
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'
$flags=@('-b','-t','8','--factory-startup','--disable-autoexec','--python-exit-code','1')
# Python 3.12 с NumPy, OpenCV, SciPy и scikit-image 0.26
python -m pip install --no-deps --only-binary=:all: --target "$w/deps" embreex==4.4.0.post1 fast-simplification==0.2.0
npm install --prefix "$w/Web" --ignore-scripts --no-audit --no-fund meshoptimizer@0.22.0 three@0.170.0 fflate@0.8.4 esbuild@0.28.2 playwright-core@1.66.1 sharp@0.35.6
$env:NODE_PATH="$w/Web/node_modules"
node "$root/strata.mjs" $r
python "$root/kit.py" $r $w
python "$root/surfaces.py" $r
python "$root/assemble.py" $r $w
python "$root/wear.py" $r $w
python "$root/bake.py" $r $w
python "$root/traverse.py" $r $w --clean
python "$root/route.py" $r $w
& $bl @flags -P "$root/studio.py" -- $r $w rack
& $bl @flags -P "$root/audit_kit.py" -- $r $w
& $bl @flags -P "$root/studio.py" -- $r $w publish Vista LeftSocket Wear Gate Threshold Approach Tablet Watch Flank Stairs Crypt Vault East Reverse Plan Gap Footing Socket Chain Secret March
python "$root/audit_site.py" $r $w
python "$root/joints.py" $r
& $bl @flags -P "$root/pillar.py" -- $r $w
python "$root/wear.py" $r $w --low
python "$root/bake.py" $r $w --low
python "$root/mobile.py" $r $w
node "$root/rack.cjs" $r
node "$root/pack.cjs" $r $w
node "$root/rack-test.cjs" $r $w
node "$root/visitor-test.cjs" $r $w
~~~

Для быстрой правки света доступен режим pbr вместо publish и список нескольких имён камер. Промежуточные кадры попадают в Workspace/views. Режим release сохраняет исходник и модели без чистовой съёмки, если не передать имена камер. После изменения конструкции пересобрать зависимые файлы. Сверить количество размещений в post.gd, опорные точки, расстановку группы и проходы. Встроенный стенд ожидает данную версию.

## Godot и запись

~~~powershell
Copy-Item "$root/project.godot","$root/post.gd","$root/post.tscn","$root/export_presets.cfg" "$r/Stand"
& $god --audio-driver Dummy --headless --path "$r/Stand" --import
& $god --audio-driver Dummy --headless --path "$r/Stand" --quit-after 7
& $god --audio-driver Dummy --headless --path "$r/Stand" --export-release "Windows Desktop" "$r/Outpost.exe"
New-Item -ItemType Directory "$w/qa/Win"
Start-Process -FilePath "$r/Outpost.exe" -WindowStyle Hidden -ArgumentList @('--audio-driver','Dummy','--log-file',"$w/qa/Win/run.log",'--','--audit',"$w/qa/Win") -RedirectStandardError "$w/qa/Win/run.err" -RedirectStandardOutput "$w/qa/Win/run.out" -Wait -PassThru
Copy-Item "$old/Source/Audio/*.wav" "$r/Source/Audio"
& "$root/movie.ps1" -Root $r -Work $w -Godot $god -Batch control -Contact
& "$root/movie.ps1" -Root $r -Work $w -Godot $god -Batch flight4k -Size 3840 -Frames 1440
& "$root/encode.ps1" -Root $r -Work $w
python "$root/audit_film.py" $r $w
python "$root/audit_film.py" $r $w Outpost-4K.mp4
~~~

Проверять в run.log строку OUTPOST_COMPLETE и отсутствие ошибок в обоих потоках, отдельно осмотреть снимки. Для создания кадров 4K оставить свободными около 25 ГБ. На ПК сборки установлены шаблоны экспорта Godot 4.8 и FFmpeg с libx264 и hevc_nvenc. Время, стоимость кадра и расположение исходников относятся к этому стенду. Эталонные видео лежат в Delivery при повторе или art/Outpost01 для первой выдачи.

Первичная регистрация через cards.py и общий register уже проведена. Для продолжения существующей карточки оформлять новую версию. Стенд не записывает данные в игру.
