# Телега мельника во дворе Бендзина

Проба для сцены Bedzin mill v14. У навеса стоит двухколёсная телега с четырьмя мешками, корзиной зерна и мотком верёвки. Ориентир по силуэту — [иллюстрации 16–17 к English Wayfaring Life](https://www.gutenberg.org/files/58530/58530-h/58530-h.htm). Это художественная интерпретация транспорта XIV века. Точная конструкция местной польской телеги по ним не установлена.

## Где результат

Локальная папка проекта `outputs/millcart` содержит следующие файлы.

- `MillCart.blend` — коллекция-ассет MillCart | Complete, 41 меш, метры, вперёд −Y, вверх Z. Три карты древесины упакованы. Колёса имеют собственные центры вращения.
- `Bedzin_Mill_v14_Cart.blend` — отдельная копия двора с четырьмя камерами. Движение всей телеги через пустышку MillCart | Axle. Нужны исходные библиотеки и текстуры замка. Три ростовых манекена скрыты в копии. Оригинал мельницы сохранил контрольную сумму.
- `Cart.png`, `Wheat.png`, `Yard.png`, `Spokes.png` — Cycles, 1800 × 1200, 22 сэмпла. Камеры Wheat и Yard расположены в 1 и 10 м от своих точек интереса.
- `SM_MillCart.fbx` — единый статический меш для проверки переноса. В `unreal.txt` записана папка отдельного тестового проекта и результаты открытия. Файлы Blender, изображения, кэш, FBX и проект Unreal остаются локально.

## Что проверено

1. Baku 0.6.1 строит ходовую часть и кузов. Blender 5.2.1 проверяет замкнутость, ориентацию граней и положительный объём каждой детали шасси.
2. Фоновый Python формирует мешки по профилям, осаживает только верхние края ткани через Cloth за восемь кадров и фиксирует результат. Плетение, зерно и верёвка заданы геометрией. Материалы используют [Rough Wood от Poly Haven](https://polyhaven.com/a/rough_wood) по [CC0](https://polyhaven.com/license) и процедурные узлы. Проверка площади всех треугольников ловит вырождение сечения на повороте петли.
3. Blender MCP открывает копию в отдельном процессе. По четырём точкам опоры рассчитан наклон. Пересечений с навесом и коновязью по BVH нет. Опоры заглублены в грунт примерно на 2–16 мм. Это проверка конкретного места. При повторном открытии обеих сцен проверка blend_paths.py не обнаружила пропавших файлов. В исходном дворе Cycles выдаёт предупреждение о превышении лимита шейдера (89 closures при лимите 64).
4. После обратного импорта FBX в Blender совпали 95 470 вершин и 172 396 треугольников. Двусторонний поиск ближайших точек дал максимум 0,000239 мм при допуске 0,001 мм. Есть совпадающие позиции, поэтому порядок индексов и нормали этим тестом не подтверждаются.
5. В UE 5.9 два отдельных запуска без рендера проверили создание и повторное открытие Static Mesh. Размеры 181,60 × 391,81 × 167,69 см, 172 396 треугольников, 21 слот материалов, один LOD. В FBX один набор UV с повторами. Для игровой версии ещё нужны материалы Unreal, сокращение числа слотов, коллизия и решение по детализации на расстоянии. Вид в UE и время кадра не проверялись.

## Повторная сборка из корня проекта в PowerShell

Нужны локальные установки Baku и Blender из cart.ps1. Во избежание перезаписи выберите новый каталог. Запускайте команды по очереди и при ошибке остановитесь.

```powershell
$d = 'zamok/millcart'
$o = 'outputs/millcart-rebuild'
New-Item -ItemType Directory -Path $o -ErrorAction Stop
$bl = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$flags = @('-b','--factory-startup','--disable-autoexec','--python-exit-code','1')
& "$d/cart.ps1" $o
& $bl @flags -P "$d/cargo.py" -- $o
$maps = @{diff='rough_wood';disp='Displacement';rough='Rough'}
foreach ($key in $maps.Keys) {
    $url = "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/rough_wood/rough_wood_${key}_2k.jpg"
    Invoke-WebRequest $url -OutFile "$o/$($maps[$key]).jpg"
}
& $bl @flags -P "$d/assemble.py" -- $o
& $bl @flags "$o/MillCart.blend" -P "$d/exchange.py"
```

Для двора задайте `$mill` путём к исходному Bedzin mill v14.blend и `$venv` каталогом окружения Blender MCP с комплектным аддоном. place_mcp.py проверяет хеш аддона и использует bridge.py из polyana/tools/baku/mcp. Координаты и имена объектов привязаны к v14. Рендер настроен под OptiX.

```powershell
$copy = "import bpy as b, sys;from pathlib import Path;p=Path(sys.argv[-1]).resolve();assert not p.exists();b.ops.object.mode_set(mode='OBJECT') if b.context.mode!='OBJECT' else None;b.ops.wm.save_as_mainfile(filepath=str(p),copy=True,relative_remap=True,compress=True)"
& $bl @flags $mill --python-expr $copy -- "$o/BedzinBase.blend"
python -I -B -X utf8 "$d/place_mcp.py" $venv "$o/BedzinBase.blend"
& $bl @flags "$o/Bedzin_Mill_v14_Cart.blend" -P "$d/pictures.py" -- final
```

Для независимой проверки UE используются локальные SeneschalLab, UnrealEditor-Cmd 5.9 и guard.py из unreal-editor-automation. Каждый запуск создаёт каталог MillTrial_* рядом с лабораторией. Скрипт проверяет конкретную версию телеги, включая размеры и число треугольников.

```powershell
python -I -B -X utf8 "$d/test_ue.py" $o | Tee-Object "$o/unreal.txt"
```

## Ассет Miller's Cart

В общей библиотеке «Сенешаль» коллекция Miller's Cart находится в каталоге «Реквизит/Хозяйство» в отдельном файле seneshal_millcart.blend. Добавление через Link создаёт один экземпляр с 41 мешем. Проверены 172 396 треугольников, три упакованные карты, ноль внешних зависимостей, миниатюра 256 × 256 и теги «телега», «повозка», cart. В библиотеке 88 коллекций. Копия двора v14 по-прежнему содержит локальную сборку с прежним именем.

Скрипт library.py запускается из корня проекта в фоновом Blender 5.2.1. Используй переменные из раздела сборки, укажи в $library путь к подключённой библиотеке. Для повторной пробы создай новый каталог вне библиотеки. В первой сборке с английским именем использован outputs/millcart/library/english.

```powershell
$stage = "$o/catalog-test"
New-Item -ItemType Directory -Path $stage -ErrorAction Stop
$cats = "$library/blender_assets.cats.txt"
& $bl @flags "$o/MillCart.blend" -P "$d/library.py" -- build $stage $cats
& $bl @flags "$stage/seneshal_millcart.blend" -P "$d/library.py" -- inspect $stage $cats
& $bl @flags -P "$d/library.py" -- link $stage $cats
```

Эти команды работают с пробной копией. Для проверки опубликованного файла подставь $library вместо $stage только в inspect и link. Библиотечный файл содержит коллекцию без рабочей сцены. Для редактирования используй MillCart.blend.
