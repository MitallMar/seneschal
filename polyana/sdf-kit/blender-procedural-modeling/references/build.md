# Вечерняя звезда · Vesper 1390

Авторская статическая модель условного графского доспеха Западной Европы около 1390 года. Жюпон закрывает корпус, внутри нет отдельной реконструкции кирасы и тела. Геральдика, материалы и рисунок пояса придуманы для проекта. Исторические ориентиры — [латунное надгробие Эндрю Латтрелла, 1390](https://www.mbs-brasses.co.uk/index-of-brasses/sir-andrew-luttrell), [бацинет 1375–1400](https://www.metmuseum.org/art/collection/search/21986), [обзор моды XIV века](https://www.metmuseum.org/essays/fashion-in-european-armor-1300-1400). Изображения источников в сцене не использованы.

## Файлы и сборка

В локальном outputs/vesper1390 находятся Vesper_1390.blend, Vesper.png, Portrait.png, Front.png, Side.png, Reverse.png и промежуточный forge3.blend. Изображение окружения [Studio Small 08](https://polyhaven.com/a/studio_small_08) от Poly Haven под [CC0](https://polyhaven.com/license) упаковано. Остальные материалы процедурные.

Для отдельного повтора из папки blender-procedural-modeling в PowerShell 7 выберите новый каталог. Нужны Baku 0.6.1 и Blender 5.2.1. Воспроизведение рендеров проверялось на OptiX.

~~~powershell
$dir = New-Item -ItemType Directory outputs/vesper-repeat -ErrorAction Stop
$d = 'scripts/vesper'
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

Из папки blender-procedural-modeling в PowerShell 7 после основной сборки можно выполнить
```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --disable-autoexec outputs/vesper-repeat/Vesper_1390.blend --python-exit-code 1 -P scripts/vesper/satin.py -- final
```
Отдельная версия и пять кадров в outputs/vesper-repeat/Satin. Уменьшен блеск стали, кольчуги и отделки. Добавлен процедурный микрорельеф, исправлено скручивание окантовки забрала. Применять однократно к исходной версии. Проверены крупный план, повторное открытие и упаковка окружения в Blender 5.2.1. Рельеф материала не меняет силуэт.
