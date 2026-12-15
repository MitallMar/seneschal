# Vesper 1390 в библиотеке Blender

Две самостоятельные коллекции в каталоге «Реквизит/Рыцарское снаряжение». UUID каталога bbee7bee-c8cc-40b7-ad50-96258788e494. В Asset Browser выбирай Link. Точка привязки в центре основания, лицевая сторона к −Y.

| Коллекция | Исходник в outputs/vesper1390 | Файл библиотеки | Меши | Треугольники до модификаторов |
| --- | --- | --- | --- | --- |
| Knight's Armor | Satin/Vesper_1390_Satin.blend | seneshal_vesper_armor.blend | 203 | 2 705 416 |
| Knight's Equipment Rack | Hall/Vesper_Hall.blend | seneshal_vesper_rack.blend | 82 | 169 756 |

Исходные сцены оставлены без изменений. Камеры, свет, фон и HDRI исключены. У стойки сохранена упакованная карта древесины из исходника (Poly Haven, Wood Table 001, CC0). Обе модели статические, детализация сохранена. Отдельная игровая оптимизация и риг в этот этап не входили.

Проверено в Blender 5.2.1 на копиях и после установки. Миниатюры 256 × 256, внешние пути отсутствуют, Link в чистой сцене дал две независимые группы с нижней границей Z = 0. Метаданные доступны по тегам «доспех», «стойка», «инструменты», armor, rack. После публикации в библиотеке 90 коллекций. Локальные файлы и миниатюры сборки в outputs/vesper1390/library, путь к резервной копии каталога и описи записан там же в backup.txt.

## Проверка и пересборка

Запускай из корня проекта в PowerShell. Задай $bl путём к Blender, $library корнем библиотеки «Сенешаль». Для пробы создай новый каталог за пределами библиотеки. В нём нужна копия актуального blender_assets.cats.txt с указанным каталогом. Следи за кодом завершения каждой команды.

```powershell
$f = @('-b','--factory-startup','--disable-autoexec','--python-exit-code','1')
$v = 'outputs/vesper1390'
$s = 'zamok/assetlib/vesper_library.py'
$out = "$v/rebuild"
New-Item -ItemType Directory $out -ErrorAction Stop
Copy-Item "$library/blender_assets.cats.txt" $out
& $bl @f "$v/Satin/Vesper_1390_Satin.blend" -P $s -- build armor $out
& $bl @f "$v/Hall/Vesper_Hall.blend" -P $s -- build rack $out
& $bl @f "$out/seneshal_vesper_armor.blend" -P $s -- inspect armor $out
& $bl @f "$out/seneshal_vesper_rack.blend" -P $s -- inspect rack $out
& $bl @f -P $s -- link both $out
```

Для проверки установленной версии замени $out на $library только в последних трёх командах. При прямом открытии файла коллекции Blender создаёт пустую сцену. Для работы используй Asset Browser либо исходные сцены.
