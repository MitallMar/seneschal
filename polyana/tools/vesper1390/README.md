# Вечерняя звезда · Vesper 1390

Авторская статическая модель условного графского доспеха Западной Европы около 1390 года. Жюпон закрывает корпус, внутри нет отдельной реконструкции кирасы и тела. Геральдика, материалы и рисунок пояса придуманы для проекта. Исторические ориентиры — [латунное надгробие Эндрю Латтрелла, 1390](https://www.mbs-brasses.co.uk/index-of-brasses/sir-andrew-luttrell), [бацинет 1375–1400](https://www.metmuseum.org/art/collection/search/21986), [обзор моды XIV века](https://www.metmuseum.org/essays/fashion-in-european-armor-1300-1400). Изображения источников в сцене не использованы.

## Файлы и сборка

В локальном outputs/vesper1390 находятся Vesper_1390.blend, Vesper.png, Portrait.png, Front.png, Side.png, Reverse.png и промежуточный forge3.blend. Изображение окружения [Studio Small 08](https://polyhaven.com/a/studio_small_08) от Poly Haven под [CC0](https://polyhaven.com/license) упаковано. Остальные материалы процедурные.

Для отдельного повтора из корня проекта в PowerShell 7 выберите новый каталог. Нужны Baku 0.6.1 и Blender 5.2.1. Воспроизведение рендеров проверялось на OptiX.

~~~powershell
$dir = New-Item -ItemType Directory outputs/vesper-repeat -ErrorAction Stop
$d = 'polyana/tools/vesper1390'
$ba = 'C:/Polyana/Tools/Baku/0.6.1/bin/ba.exe'
$env:BAKU_RUNTIME_DIR = 'C:/Polyana/Tools/Baku/runtime'
$s = 'vesper-' + [guid]::NewGuid().ToString('N')
curl.exe -fsSL https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/studio_small_08_2k.hdr -o "$dir/studio_small_08_2k.hdr"
if ($LASTEXITCODE) {throw 'HDR'}
$cfg = @{path=($dir.FullName.Replace('\','/')+'/forge3.blend')} | ConvertTo-Json -Compress
& $ba --session $s session.reset
try {
    & $ba --session $s script --params $cfg "$d/forge.js"
    if ($LASTEXITCODE) {throw 'Baku'}
} finally { & $ba --session $s session.shutdown }
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --disable-autoexec "$dir/forge3.blend" --python-exit-code 1 -P "$d/finish.py" -- final
~~~

## Проверка и границы

Baku строит форму и декор. Фоновый Python добавляет 18 503 кольца по поверхностям Baku, толщины, фаски, материалы, студию и рендеры. Blender MCP не понадобился. При чтении промежуточной сцены 5.3 Blender предупреждает о версии. Итог пересохранён в 5.2.1 и открыт повторно. Проверка blend_paths показала ноль внешних зависимостей. 203 объекта модели, 1 364 777 вершин и 1 346 764 полигона до модификаторов. Проверены пять статических видов. Фон при рендере поворачивается к камере скриптом, в файле выставлен для Vesper.

Кольца и накладки допускают пересечения. Крупный план забрала показывает переходы между полосами геометрии. Посадка на тело, подвижность сочленений, развёртки, ретопология и риг остаются вне этого этапа. Для анимации стоит сделать облегчённый вариант кольчуги.

## Матовая сталь · Satin

Из корня проекта в PowerShell 7 после основной сборки можно выполнить
```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --disable-autoexec outputs/vesper1390/Vesper_1390.blend --python-exit-code 1 -P polyana/tools/vesper1390/satin.py -- final
```
Отдельная версия и пять кадров в outputs/vesper1390/Satin. Уменьшен блеск стали, кольчуги и отделки. Добавлен процедурный микрорельеф, исправлено скручивание окантовки забрала. Применять однократно к исходной версии. Проверены крупный план, повторное открытие и упаковка окружения в Blender 5.2.1. Рельеф материала не меняет силуэт.

## Стойка Vesper · Hall

Локальная сцена outputs/vesper1390/Hall/Vesper_Hall.blend. Общий вид Hall.png, стойка Display.png, фрагмент Detail.png. Стилизация для персонажа конца XIV века. Арки и четырёхлистники навеяны готическим декором [из собрания Метрополитен-музея](https://www.metmuseum.org/art/collection/search/463316). Это авторская экспозиция, без притязания на музейную реконструкцию. Древесина [Wood Table 001](https://polyhaven.com/a/wood_table_001) Poly Haven, CC0.

Повтор в новой копии проекта после Satin, PowerShell 7 из корня проекта. Для MCP нужен путь к venv MCP for Blender с аддоном 2.3 протокола 19. Проверка сверяет хеш аддона и PID отдельного редактора.

~~~powershell
$d='polyana/tools/vesper1390'
$o='outputs/vesper1390/Hall'
New-Item -ItemType Directory $o -ErrorAction Stop
curl.exe -fsSL https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/wood_table_001/wood_table_001_diff_2k.jpg -o "$o/wood.jpg"
& "$d/hall.ps1" $o
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --disable-autoexec "$o/../Satin/Vesper_1390_Satin.blend" --python-exit-code 1 -P "$d/hall.py" -- final
python -I -B -X utf8 "$d/check_hall.py" $venv "$o/Vesper_Hall.blend"
~~~

Baku 0.6.1 создал 82 объекта, 87 122 вершины. Фоновый Blender 5.2.1 объединил их с рыцарем, собрал материалы и три камеры. Стойка и пять предметов имеют отдельные родительские объекты. Статическая композиция, без рига и физики. Обе текстуры упакованы. В отчёте blend_paths есть gallery.blend как источник импорта 82 локальных сеток (library_weak_reference), подключённых библиотек нет. MCP при повторном открытии проверил коллекции, материалы, упаковку и проекцию габаритов стойки в Hall и Display. Для первой версии отдельного кадра он выявил обрезку при соотношении сторон сохранённой сцены. Камера скорректирована. Сравнение времени инструментов здесь некорректно, задачи у них разные.

## Patina · лёгкие следы использования

Ветка материалов для Cycles на основе исходного Hall. Волокна и поры древесины переданы картами Wood Table 001 от Poly Haven (CC0), цветом, высотой и шероховатостью 4K. Остальные материалы используют процедурный рельеф, локальные изменения цвета и шероховатости. Износ не меняет силуэты. В режиме Solid эти эффекты не видны.

~~~powershell
$d='polyana/tools/vesper1390'
$o='outputs/vesper1390/Hall'
New-Item -ItemType Directory "$o/Patina" -Force
foreach ($n in 'diff','disp','rough') {
    curl.exe -fsSL "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/4k/wood_table_001/wood_table_001_${n}_4k.jpg" -o "$o/Patina/$n.jpg"
}
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --disable-autoexec "$o/Vesper_Hall.blend" --python-exit-code 1 -P "$d/patina.py" -- final
~~~

В outputs/vesper1390/Hall/Patina находятся Vesper_Hall_Patina.blend и рендеры Hall, Display, Detail и Timber. Проверено повторное открытие в Blender 5.2.1, все четыре изображения упакованы, связанных библиотек нет. Сохранилась отметка об источнике импорта gallery.blend. Исходная версия Hall не перезаписывается.

## Hand · ручная отделка формы

Исходник — Patina. Отдельная сцена outputs/vesper1390/Hall/Patina/Hand/Vesper_Hall_Hand.blend и пять PNG в той же папке. Общий кадр Hall, стойка Display, фрагмент Detail, дерево Timber и сумка Leather. Свет и материалы сохранены. Добавлены неодинаковые фаски и локальные вмятины на дереве, мягкий объём и шов сумки, неровность окантовки щита, складки жюпона и небольшая асимметрия пластин. Изменения статические. Проверка движения и полная проверка пересечений в эту версию не входят.

~~~powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --disable-autoexec outputs/vesper1390/Hall/Patina/Vesper_Hall_Patina.blend --python-exit-code 1 -P polyana/tools/vesper1390/hand.py -- final
~~~

Проверено повторное открытие в Blender 5.2.1, 310 объектов, упакованные изображения, нет подключённых библиотек. Для Sledge, Post, Rails, Foot, Cap, Moulding, Capping после модификаторов не обнаружены неманифолдные рёбра и грани площадью меньше 1e-13 м².
