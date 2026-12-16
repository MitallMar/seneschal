# Процедурное моделирование в Blender

Начни с [общего скилла](blender-procedural-modeling/SKILL.md). Он задаёт порядок работы от силуэта до материала и помогает выбрать технику для каждой детали. Два специализированных скилла отвечают за [генерацию полем](blender-forma-formuloy/SKILL.md) и [контроль сетки](blender-sdf-check/SKILL.md).

## Как передать агенту

Распакуй комплект. Для установки скопируй три папки blender-* целиком в ~/.codex/skills/ и открой новый чат. Если одноимённая версия уже есть, сначала сравни их. Для разовой работы достаточно дать агенту путь к общему SKILL.md и папке комплекта. Единый Markdown удобен для чтения, скрипты находятся в ZIP.

### Пример задания

> $blender-procedural-modeling Сделай в Blender выставочную модель рыцаря в латах. Возьми из опыта Vesper способ построения пластин, кантов и матовой стали. Начни с серого силуэта и пробы одного наплечника. Проверь нахлёст в профиль. Сохрани генератор, сцену и пять ракурсов, включая крупный план металла. Укажи, какие части скрыты и не моделировались.

> $blender-forma-formuloy Создай приземистую саламандру длиной 160 мм с плавным переходом туловища в хвост. Проверь просветы между пальцами и посадку на грунт. Сохрани параметры, серую форму, окрашенную версию и отчёт $blender-sdf-check до и после кожи.

## Повтор примеров

Для рыцаря смотри [разбор модели](blender-procedural-modeling/references/vesper.md) и [сборку](blender-procedural-modeling/references/build.md). Исходный способ требует Baku 0.6.1, Blender 5.2.1, OptiX и HDRI. Пути в примере указывают на установку автора. Подставь локальные пути. Запускай сборку в копии комплекта.

Для органики нужны внешний Python и Blender. Ниже PowerShell 7 из распакованной папки. Папка run должна быть новой для каждого опыта. Команды установки нужны один раз. В проверенной среде использованы Python 3.12.10, NumPy 2.5.5, SciPy 1.18.1, scikit-image 0.26.0.

~~~powershell
$kit = (Get-Location).Path
python -m venv .venv
$py = "$kit/.venv/Scripts/python.exe"
& $py -m pip install numpy scipy scikit-image
$src = "$kit/blender-forma-formuloy/scripts"
$qa = "$kit/blender-sdf-check/scripts/check.py"
$bl = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$run = New-Item -ItemType Directory run -ErrorAction Stop
Set-Location $run.FullName
New-Item -ItemType Directory work,outputs
~~~

### Гриб за два вызова

~~~powershell
& $py "$src/seed.py" && & $py $qa mushroom.npz
~~~

Импортируй mushroom.obj в Blender с осью вверх Z, вперёд −Y и масштабом 1. В файле координаты в метрах. Получится форма шириной около 42 мм без материала. Для нового объекта измени model и границы расчёта в копии seed.py.

### Жаба по этапам

~~~powershell
& $py "$src/toad/form.py" 0.6 && & $py $qa work/base.npz
& $bl -b --factory-startup --python-exit-code 1 -P "$src/toad/studio.py" -- clay
& $py "$src/toad/skin.py" && & $py $qa work/skin.npz
& $bl -b --factory-startup --python-exit-code 1 -P "$src/toad/studio.py" -- save preview
~~~

Выполняй построчно, при ошибке остановись. В work лежат сетки и проверочные кадры, в outputs — Spotted Toad.blend. Только фоновый Blender, поскольку studio.py сбрасывает сцену. В переносной версии графитовый подиум заменяет внешний песок. Для исходной плотности в новой папке поставь шаг 0.32 и замени save preview на final для пяти больших кадров.

## Что проверено

Три SKILL.md прошли quick_validate. Гриб дал 23 386 вершин, отрицательная проверка с ожиданием двух частей вернула ошибку. Пробная жаба при шаге 0,6 мм дала 194 810 вершин тела и три кадра preview. Тело до и после кожи и исходная сетка 0,32 мм (1 167 686 вершин) прошли проверку связности и рёбер. Пробная сцена и ранее собранная Vesper Satin открыты в Blender 5.2.1 без внешних зависимостей. Генератор рыцаря повторно не запускался. Риг и игровая оптимизация в комплект не входят.

На машине проекта контрольные материалы находятся в outputs/sdf-kit-test и outputs/vesper1390/Satin. Тяжёлые сцены в архив не включены.
