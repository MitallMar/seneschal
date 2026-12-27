# Воспроизведение MoCap02

[Результаты](README.md) · [Условия до опыта](PROTOCOL.md) · [MoCap01](../mocap01/BUILD.md)

На исходной машине готовый просмотр лежит в C:/Polyana/Dolya/qa/MoCap02. Для повторения нужны локальные исходники и архивы двух версий, сторонний Video2Rig, модель DINOv2, MSVC x64, Windows, драйвер NVIDIA и переносной Godot. Публичный репозиторий содержит исходный код и результаты в тексте. Ни обучение, ни сеть, ни Blender для просмотра готового стенда не требуются.

## Изолированная копия

PowerShell 7 из корня проекта. Использовать для повтора **новую** папку. Ни один шаг не редактирует исходники моделей. На исходной машине проверены CPython 3.12.10, Blender 5.2.1, Godot 4.8 stable 6b1d9928d, RTX 5070 Ti, Torch 2.14.1+cu130, Transformers 5.26.0. Для весов нужны только config.json и model.safetensors, загруженные в лабораторию. После загрузки скрипты работают с HF_HUB_OFFLINE=1 и USE_HUB_KERNELS=NO. В первой малой пробе при возврате из eval в train Transformers пытался разрешить версию внешнего ядра активации. Поэтому установлен запрет загрузки ядер и явно выключен этот режим у модели.

~~~powershell
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$s='polyana/ustye/workshop/mocap02'
$q='C:/Polyana/Dolya/qa/MoCap02Replay'
$art='C:/Polyana/Dolya/art'
$archive="$art/HoundTurn02"
$trial="$art/HoundRun01/logs/1227-131225-272708-head-poses"
$bl='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$snap='polyana/codex-skills/packages/character-experiment/scripts/snapshot.py'
if (Test-Path $q) {throw 'Нужна новая папка'}
New-Item -ItemType Directory $q,"$q/logs","$q/v10","$q/v11","$q/vendor","$q/dinov2-small" | Out-Null
$src=@{v10="$archive/v02";v11="$art/HoundRun01/v01"}
foreach ($ver in 'v10','v11') {
    python -I -B -X utf8 polyana/ustye/library/library.py verify "DI-0001@$ver"
    $p=$src[$ver]
    python -I -B -X utf8 $snap record $p "$q/$ver.json" Hound.glb Hound.blend motion.json
    Copy-Item "$p/Hound.blend","$p/Hound.glb","$p/motion.json" "$q/$ver/"
    python -I -B -X utf8 $snap copy "$q/$ver" "$q/$ver.json"
}
$env:GIT_LFS_SKIP_SMUDGE='1'
$v="$q/vendor/video2rig"
git clone --no-hardlinks --no-checkout C:/Polyana/Dolya/qa/MoCap01/vendor/video2rig $v
git -C $v checkout --detach 2b94937fb532942ad8c54958d4263fcbf87d44da
uv venv --python 3.12 "$q/.venv"
$py="$q/.venv/Scripts/python.exe"
Get-Content "$s/requirements.txt" | Where-Object {$_ -notlike 'torch==*'} | Set-Content -Encoding utf8 "$q/deps.txt"
uv pip install --python $py --only-binary :all: -r "$q/deps.txt"
uv pip install --python $py --only-binary :all: torch==2.14.1+cu130 --index-url https://download.pytorch.org/whl/cu130
uv pip check --python $py
$rev='ed25f3a31f01632728cabb09d1542f84ab7b0056'
foreach ($file in 'config.json','model.safetensors') {
    curl.exe -fsSL --retry 2 -o "$q/dinov2-small/$file" "https://huggingface.co/facebook/dinov2-small/resolve/${rev}/$file"
}
if ((Get-FileHash "$q/dinov2-small/config.json").Hash -ne '1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d') {throw 'DINO config'}
& "$s/build.ps1" -Root $q
foreach ($ver in 'v10','v11') {
    & $bl -b --factory-startup --disable-autoexec "$q/$ver/Hound.blend" --python-exit-code 1 --python C:/Polyana/Tools/Seneschal/blend_paths.py
    & $bl -b --factory-startup --disable-autoexec "$q/$ver/Hound.blend" --python-exit-code 1 --python "$s/extract.py"
}
~~~

Вместо локальной копии стороннего кода можно взять указанный коммит из [репозитория Video2Rig](https://github.com/canitcode/video2rig/tree/2b94937fb532942ad8c54958d4263fcbf87d44da). Проверить отдельно лицензию при выходе за рамки опыта. Файл модели [DINOv2 Small](https://huggingface.co/facebook/dinov2-small/tree/ed25f3a31f01632728cabb09d1542f84ab7b0056) проверяется по SHA-256 в learn.py. Обоим рабочим файлам Blender нужны нулевые missing и manual. Экспортёр upstream предупреждает об устаревании Material.use_nodes в Blender 6.0.

## Рендер, обучение и слепая серия

~~~powershell
function Invoke-MoCapStage([string]$Name,[string[]]$Params) {
    & $py -I -B -X utf8 "$s/$Name.py" $q @Params
    if ($LASTEXITCODE -ne 0) {throw "Ошибка шага $Name"}
}
Invoke-MoCapStage validate @()
Invoke-MoCapStage synth @('smoke','valid','check','train')
Invoke-MoCapStage partition @('smoke')
Invoke-MoCapStage partition @('valid','check','train')
Invoke-MoCapStage learn @('--smoke','--steps','200')
Invoke-MoCapStage learn @()
Invoke-MoCapStage capture @('dev')
Invoke-MoCapStage readfilm @('dev')
Invoke-MoCapStage observations @('dev')
Invoke-MoCapStage test02 @()
Invoke-MoCapStage series @('dev','plan')
Invoke-MoCapStage series @('dev','IK')
& "$s/runseries.ps1" -Root $q
Invoke-MoCapStage series @('sealed','stock','3')
Invoke-MoCapStage series @('sealed','RGB')
Invoke-MoCapStage bench02 @('c00')
Invoke-MoCapStage order_check @('c00')
Invoke-MoCapStage stress @()
Invoke-MoCapStage colour_check @()
~~~

В исходной разработке два пробных движения dev были прочитаны промежуточными весами при обучении. Для новой пробы после обучения выше используются последние выбранные веса. Эти движения служат настройке. Итоговые stress и colour_check заново читают кадры замороженной сетью. Подбор порога идёт только по valid. Файл check относится к независимым случайным позам. Слепая серия использует **целые** контрольные клипы. runseries сначала фиксирует веса, порог, исходники и контрольные суммы в trials/freeze.json, потом создаёт материал. Воспроизведение с новым обучением не требует побайтового совпадения GPU-вычислений. Для сравнения в пределах одной серии нужны одинаковые контрольные суммы наблюдений.

Рабочие каталоги разделены по ролям. В fixture есть только нейтральная геометрия, веса, оси и таблица имён. В vault находятся позы и правильные ответы. Потребитель получает BGR, матрицы камер, порядок видов и метки времени из sealed/film. Сырые и синхронизированные оценки обеих групп карт — в raw и sync. Порядок 56 точек зафиксирован в fixture/keypoints.json. Предсказания по разным условиям находятся в obs. Поля seen и guess разделяют принятые и слабые наблюдения, admitted задаёт весь разрешённый набор, conf=0 означает отсутствие. Для двух условий идеальных проекций в obs хранится явная пометка ORACLE. Правильная видимость для оценки хранится отдельно в vault. В floor оставлены только приращения горизонтального переноса.

Для сравнения результатов команда plan использует совпадение всех пикселей, показаний сети и перемещения площадки. По совпадающим входам решатель запускается один раз. В первой серии CPU-расчёты stock и RGB шли параллельно, результаты хранятся в разных файлах. Три процесса stock ограничены одним потоком каждый. Для проверки времени чтения есть отдельный bench02. Названия клипов сопоставляет только следующий этап. При повторном замере с перестановками order_check догружает в неполную группу начальные кадры до размера, кратного 16 изображениям, и отбрасывает дополнение. Размер батча влияет на округление при BF16. Исходная серия опубликована без этой доработки.

## Стенд и измерение

~~~powershell
Invoke-MoCapStage engine02 @('setup',$archive)
Invoke-MoCapStage engine02 @('import')
Invoke-MoCapStage engine02 @('head','verify')
Invoke-MoCapStage engine02 @('head','parse')
Invoke-MoCapStage quality @()
Invoke-MoCapStage pack02 @()
Invoke-MoCapStage engine02 @('head','sample')
function Get-MoCapLog([string]$Suffix) {
    (Get-ChildItem "$q/logs" -Directory -Filter "*-$Suffix" | Sort-Object Name | Select-Object -Last 1).FullName
}
$dump=Get-MoCapLog 'head-sample'
Invoke-MoCapStage audit02 @($archive,$trial,$dump,'--jobs','4')
Invoke-MoCapStage report02 @()
Invoke-MoCapStage ui @()
Invoke-MoCapStage transfer @('export','trio','edge')
Invoke-MoCapStage transfer @('import')
Invoke-MoCapStage transfer @('head','transfer')
$transferDump=Get-MoCapLog 'head-transfer'
Invoke-MoCapStage transfer @('verify',$transferDump)
& $bl -b --factory-startup --disable-autoexec --python-exit-code 1 --python "$s/reopen.py" -- $q
Invoke-MoCapStage closure @()
Invoke-MoCapStage transfer @('assembled','import')
Invoke-MoCapStage transfer @('assembled','head','transfer')
$linkedDump=Get-MoCapLog 'head-transfer'
Invoke-MoCapStage closure @($archive,$trial,$linkedDump)
Invoke-MoCapStage encoded_test @()
Invoke-MoCapStage engine02 @('head','coded',"$q/encoded")
$videoDump=Get-MoCapLog 'head-coded'
Invoke-MoCapStage encoded_test @($videoDump)
Invoke-MoCapStage engine02 @('smoke')
foreach ($size in '1280x720','1440x810','1920x1080') {
    Invoke-MoCapStage engine02 @('window','drive','--size',$size)
}
$drive=Get-MoCapLog 'window-drive'
Invoke-MoCapStage guide @($drive)
Invoke-MoCapStage engine02 @('window','director','pair','edge','--size','1920x1080')
$film=Get-MoCapLog 'window-director'
& $py -I -B -X utf8 "$s/encode02.py" $film "$q/Захват.mp4"
& "$s/shortcut.ps1" -Root $q
Invoke-MoCapStage release02 @($film,'--table')
foreach ($ver in 'v10','v11') {
    python -I -B -X utf8 $snap verify $src[$ver] "$q/$ver.json"
    python -I -B -X utf8 polyana/ustye/library/library.py verify "DI-0001@$ver"
}
~~~

Все вызовы Godot выполняет engine02 через проверенный engine.py с --audio-driver Dummy и отдельным переносным профилем. Сохраняются код выхода, журнал, stdout, stderr. В папке Stand лежат обе копии GLB, фактическое воспроизведение проверено через AnimationPlayer. В measure файлы с четвертями кадров, в trials хеши входов, scores.csv, vision.json, run.json, totals.json, seams.json, joins.json и handoff.jsonl. Номера тиков в передаче включают обе границы, один тик равен 1/240 с. В битовых масках 1 означает пересечение у пальцев, 2 у запястья, 4 сильный сгиб. Для новой модели подобрать свой профиль. Не заменять хеши старой проверки в Кинематике.

Повторная таблица записывается в trials/RESULTS.csv. Сверка готовой серии без --table читает опубликованный RESULTS.csv. Флаг timing в этой таблице относится к отклонению максимума длины до двух кадров и к обнаружению начала низкой малоподвижной опоры в пределах двух кадров от 9-го. Поля cross и bend подсчитаны на 240 Гц. Для проверки локальной страницы задать PW_CORE и CHR_BIN для playwright-core и установленного Chrome, затем выполнить `node "$s/test_guide.cjs" "$q/index.html"`.

После приёмки исходные PNG монтажного прогона, кроме сохранённых контрольных примеров, могут отсутствовать. Для повторного кодирования сначала сделать новый оконный прогон director. Если ролик уже существует, выбрать новый путь. Для нового экспорта вместо перезаписи Capture или Assembly повторить сборку в отдельной лаборатории.
