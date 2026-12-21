# geometry.py — проверка согласованности четырёх проекций

Автономный инструмент 1.1 измеряет силуэты, масштаб, сдвиг, форму и просветы.
Решение о правке принимает оператор. Нужны Python 3.10+, Pillow и NumPy.
Внешние сервисы, GPU, база данных и запись во входной каталог не используются.

## Запуск

```powershell
$py = Join-Path $env:LOCALAPPDATA "Comfy-Desktop\ComfyUI-Installs\ComfyUI\ComfyUI\.venv\Scripts\python.exe"
$g = 'polyana/comfy/klein_mv/geometry01'
& $py -I -B -X utf8 "$g/geometry.py" --input sheets --output results.json
& $py -I -B -X utf8 "$g/test_geometry.py" -v
```

`--input` — каталог с PNG-листами 2048×2048 RGB, по одному листу на предмет.
Раскладка квадрантов 1024×1024: **F** слева сверху, **L** справа сверху,
**B** слева снизу, **R** справа снизу. Имена файлов становятся `id`
(`<stem>.png` → `<stem>`). Пишется только явно указанный `--output`.
Нужен новый выходной файл. Необязательный `--rules rules.json` описан ниже. Без него выдаётся полный
числовой результат. Выход — UTF-8 JSON, ключи и числа детерминированы
(округление до 6 знаков; неопределённость — `null`).

## Метод

1. **Сегментация.** `s = max(R,G,B)`; объект — `s >= 8`, фон — `< 8`.
   8-связные компоненты площадью `< 32 px` отбрасываются как шум. Все значимые
   ветви сохраняются, выбирается не только самая большая компонента.
   Внутренний фон — 4-связные компоненты, не касающиеся рамки, площадью `>= 32 px`.
   Это сохраняет отверстия, в том числе узкие. Касание рамки (bbox выходит на
   `0` или `1023`) помечает силуэт как обрезанный и переводит лист в
   `analysis_status: "uncertain"`.
2. **Панель.** Для каждого вида измеряются `bbox`, площадь, компоненты,
   отверстия, занятые колонки/строки и промежутки между ними. Геометрически
   значимыми (`major`) считаются компоненты и отверстия площадью `>= 512 px`;
   меньшие остаются в измерениях с `major: false` и не считаются
   топологическим расхождением.
3. **Противоположные виды.** `B` и `R` отражаются горизонтально относительно
   оси панели (`x' = 1023 - x`). Для пары измеряются:
   - сдвиг: разности центров bbox `(dx, dy)` и краёв `top/bottom` (в координатах
     уже отражённого вида);
   - масштаб/высота: `h_b/h_a - 1`; после изотропного выравнивания по высоте —
     остаточная относительная разность ширины;
   - форма: bbox каждого вида обрезается, отдельно масштабируется nearest-
     neighbour до высоты 256 px, центрируется по bbox; считаются IoU, Dice,
     `1 - IoU`, доля пикселей дальше 1 канонического пикселя от другого
     силуэта, IoU и покрытие `major`-отверстий, число совпавших отверстий.
   Ширина F и ширина L **не** сравниваются как обязательные: это разные
   измерения предмета.
4. **Глубина/ширина с учётом высоты.**
   `front_width_over_height = mean(w/h для F,B)`;
   `profile_depth_over_height = mean(w/h для L,R)`;
   `depth_to_width_height_normalized = profile_depth_over_height / front_width_over_height`.
   Дополнительно дано отношение экстентов без нормировки. Если высоты/пары
   недостоверны, поля `dimensions.reliable` и `pairs.*.reliable` равны `false`;
   при неполном наборе остаются частичные измерения, их нельзя использовать для решения.
   Средние вертикальные центры и высоты пары FB дополнительно сравниваются с LR.
   Сдвиг свыше максимума из 2 пикселей и 0,5% средней высоты даёт CROSS_VERTICAL_OFFSET.
   Разница средних высот больше 1% даёт CROSS_HEIGHT_MISMATCH. Панель высотой
   меньше 16 пикселей отмечается INSUFFICIENT_HEIGHT, сравнение формы пропускается.
5. **Сигнал ветвей/проёмов профиля.** `profile_structure` содержит для L и R
   число компонент (всех и major), отверстий (всех и major), занятых сечений
   по колонкам/строкам и максимальные разрывы. Это позволяет увидеть
   разнести наблюдения о щелях и глубине. Для развилки на общем основании
   `open_split_height_fraction` измеряет длину самой длинной серии горизонтальных
   сечений с широким зазором между значимыми участками в долях высоты. Закрытые
   отверстия заполняются только для этого показателя. Учитываются участки от
   3% ширины (минимум 3 пикселя), зазор от 8% (минимум 4 пикселя).
   `persistent_open_split` включается от 10% высоты, без вердикта о корректности.

### Глобальные допуски предупреждений

Они одинаковы для всех предметов и не являются приёмкой/отклонением:
`|height_rel_difference| > 0.01`; `|width_after_height_scale_rel_difference| > 0.02`;
`|center_dx| > max(2 px, 0.01 * mean_width)`; `|center_dy| > max(2 px, 0.005 * mean_height)`;
`IoU_loss > 0.01` или `tolerant_miss > 0.01`; форма major-отверстий:
`hole_iou_loss > 0.05` или минимальное покрытие `< 0.95`.
Число major-компонент/отверстий и занятых сечений сравнивается на равенство.
Порог сегментации, минимальные площади, major-порог и эти допуски перечислены
в `results.json → method`.

## JSON

Верхний уровень: `tool`, `input`, `method`, `summary`, `rules`, `objects`.
`objects` — словарь по `id`; у каждого:

- `analysis_status`: `measured` (все четыре вида непустые и не обрезаны) или
  `uncertain` для недостоверных входов. Причины указаны в `status_reasons`.
- `panels.F/L/B/R`: `foreground_pixels`, `bbox` (`x0,y0,x1,y1,width,height,cx,cy`),
  `clipped`, `components`, `holes` (с `area`, `bbox`, `centroid`, `fill_ratio`),
  `major_component_count`, `major_hole_count`, `column_spans/gaps`,
  `row_spans/gaps`, `topology`;
- `pairs.FB`, `pairs.LR`: `placement`, `scale`, `shape`, `structure_equal`,
  `reliable`, а для недоступной пары — `available: false` и `reason`;
- `dimensions`: ширины/глубины/высоты, три нормированных показателя и
  `depth_to_width_height_normalized`, `views_used`, `reliable`;
- `profile_structure`, `warnings` (`code`, `pair`/`view`, `message`, `measured`,
  `limit`), `warning_codes`, `summary`.

Коды предупреждений: `HEIGHT_SCALE_MISMATCH`, `WIDTH_EXTENT_MISMATCH`,
`HORIZONTAL_PLACEMENT_MISMATCH`, `VERTICAL_PLACEMENT_MISMATCH`,
`SILHOUETTE_MISMATCH`, `HOLE_TOPOLOGY_MISMATCH`, `HOLE_SHAPE_MISMATCH`,
`COMPONENT_TOPOLOGY_MISMATCH`, `OCCUPANCY_STRUCTURE_MISMATCH`,
`CLIPPED_SILHOUETTE`, `EMPTY_VIEW`, `IMAGE_SIZE_INVALID`, `IMAGE_MODE_INVALID`,
`IMAGE_FORMAT_INVALID`, `IMAGE_READ_ERROR`.
Предупреждение — основание для проверки, а не автоматический вердикт.

## `--rules`

Схема: `{"version": 1, "defaults": {...}, "objects": {"<id>": {...}}}`.
Проверяются только явно присутствующие ключи; `defaults` действует на все
листы, `objects` уточняет лист. Неизвестный ключ/лист или неверный тип —
ошибка входа (код 2), без «молчаливого» пропуска. Поддерживаются:

- пары: `max_height_rel_diff`, `max_width_rel_diff`, `max_center_dx_px`,
  `max_center_dy_px`, `max_shape_iou_loss`, `max_tolerant_miss`,
  `max_hole_xor_fraction`, `require_equal_hole_count`,
  `require_equal_component_count`;
- размеры: `min_/max_depth_width_ratio`, `min_/max_front_width_over_height`,
  `min_/max_profile_depth_over_height`;
- профиль (проверяется для L и R): `min_/max_profile_hole_count`,
  `min_/max_profile_component_count`, `min_/max_profile_column_span_count`.

Пример:

```json
{
  "version": 1,
  "defaults": {"max_height_rel_diff": 0.01, "require_equal_component_count": true},
  "objects": {
    "<id>": {"max_shape_iou_loss": 0.02, "min_depth_width_ratio": 0.2,
             "max_profile_hole_count": 2}
  }
}
```

Каждая проверка получает `pass`, `fail` или `not_evaluated` (если вид/пара
недостоверна); `rules` при этом **не меняет** `analysis_status` и список
предупреждений. Автоприёмки, автоисправления и подбора порогов по предметам нет.

## Ограничения

Проверяется только согласованность двумерных внешних контуров и просветов.
Не проверяются цвет, материал, текстура, семантика, внутреннее устройство,
завершённость 3D и настоящая ортографичность. Тёмные пиксели внутри объекта
ниже порога неотличимы от фона; мелкие щели/царапины могут быть фактурой или
дефектом рисунка. `depth_to_width_height_normalized` — отношение габаритов
проекций, а не доказанная физическая глубина. Совпадение силуэтов не доказывает,
что предмет существует в 3D; несовпадение доказывает лишь различие изображений
(с точностью до порога). Для смысловых требований нужны явно заданные
художником нормы в `rules`.
