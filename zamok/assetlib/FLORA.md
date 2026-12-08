# Библиотека растительности «Сенешаль» (с 06.12.2026)

## Где что
- `C:\Seneshal\Assets\seneshal_flora.blend` — образцы растительности: коллекция `veg_protos` и 34 группы `vp_*` (175 объектов). Около 414 МБ, сохраняется со сжатием.
- `C:\Seneshal\Assets\textures\flora\<id>\` — текстуры растительности (95 файлов, около 630 МБ). Пути внутри библиотеки относительные: папку `Assets` можно переносить целиком.
- `C:\Seneshal\Assets\build\` — код (**главные копии**):
  - `flora_build.py` — пересборка образцов: шаги, сохранение, сверка;
  - `tree_lib.py` — свои деревья и кусты, тростник, рогоз, осока;
  - `herb_build.py` — свои травы и пятна луговой травы (вынесено из `herb_lib.py` замка);
  - `veg_patch_build.py` — пятна травы из Poly Haven (вынесено из `veg_lib.py` замка);
  - `stone_build.py` — дорожные камешки (вынесено из `road_lib.py` замка);
  - `flower_build.py` — цветы и разнотравье ранней осени и их куртины (06.12, задача 3а);
  - `field_build.py` — суслоны, овёс, всходы, стерня, комья пашни (06.12, задача 8);
  - `edge_build.py` — крапива, спорыш, куртины у стен и обочин, стога на жерди (06.12, задача 7);
  - `shore_build.py` — кубышка на воде `vp_nuphar`, камни `vp_rocks` и плавник `vp_driftwood` из Poly Haven, полоса намокания и тины на них (06.12, задача 4);
  - `floralib.py` — метки ассетов, описания, каталоги, превью.
- `C:\Seneshal\Assets\build\previews\flora\` — миниатюры групп, `previews\flora\trees\` — миниатюры отдельных деревьев.
- Копии файла библиотеки — `C:\Seneshal\Assets_backup\seneshal_flora_*.blend` (`flora_build.save()` кладёт их сам).

## Как замок берёт растительность
- В `Bedzin castle rework.blend` коллекция `veg_protos` подключена **ссылкой** (Link) и исключена из слоя вида: образцы стоят в нуле один в другом.
- Рассев (`valley_veg_*`, коллекция `veg`) остаётся в файле замка и берёт группы `vp_*` входом модификатора, как и раньше.
- **Имена коллекций и объектов в библиотеке не менять**: ссылка из замка и код рассева ищут их по имени.

## Пересборка образцов
Шаги (`FB.steps()` печатает список):

| Шаг | Что строит |
|---|---|
| `trees` | свои деревья и кусты: `vp_tr_dry`, `vp_tr_wet`, `vp_sh_dry`, `vp_sh_wet` (+ обрезка коры у `alder_2`, см. ниже) |
| `water_herbs` | тростник ×8, рогоз ×5, осока ×7: `vp_reed`, `vp_cattail`, `vp_sedge` (06.12: новые варианты — низкий и с сухими стеблями тростник, густой и осенний рогоз, кочки и высокая осока) |
| `herbs` | свои травы: `vp_h_cocksfoot`, `vp_h_timothy`, `vp_h_bent`, `vp_h_clover`, `vp_h_plantain`, `vp_h_dry` |
| `meadow` | пятна луговой травы `vp_patch_mtall`, `vp_patch_mlow` — собираются из своих трав и Poly Haven, поэтому после `herbs` |
| `patches` | пятна травы `vp_patch_tall`, `vp_patch_short` (из Poly Haven `vp_gm1`, `vp_gm2`, `vp_gb`) |
| `road_stones` | дорожные камешки `vp_road_stones` |
| `flowers` | цветы и разнотравье ранней осени `vp_f_plants` (12 видов × 3, `flower_build.py`, 06.12) |
| `flower_patches` | куртины цветов `vp_fl_meadow`, `vp_fl_ruderal`, `vp_fl_dry` — после `flowers` |
| `nuphar` | кубышка на воде `vp_nuphar` — пятна листьев ×5 (`shore_build.py`, 06.12) |
| `bk_trees` | деревья BlenderKit `vp_bk_trees` — ива белая, берёза повислая (`bk_build.py`, 06.12, задача 6а — проба; заготовки листьев — `vp_bk_parts`, скрыты). Импорт из `Assets\downloads\blenderkit\<id>\<id>.blend`, картинки — `Assets\textures\flora\bk_<id>\`; повтор не дублирует |
| `shore_props` | камни `vp_rocks` (rock_moss_set_01 ×6, rock_moss_set_02 ×7) и плавник `vp_driftwood` (dead_tree_trunk_02, dry_branches_medium_01 ×3) — импорт из `Assets\downloads\polyhaven\<id>_2k.blend`, повтор не дублирует |
| `edge_plants` | крапива ×3 и спорыш ×3 `vp_e_plants` (`edge_build.py`, 06.12, задача 7 — мелочи у стен и дорог) |
| `edge_patches` | куртины крапивы с лопухом `vp_e_nettle` ×8, ковёр обочин `vp_e_wayside` ×6, гнёзда между колеями `vp_e_wayplants` ×6 — после `edge_plants`, `herbs`, `flowers` |
| `hay` | стога на жерди `vp_e_hay` ×4 (`e_hay_3` — старый, потемневший) |
| `field` | поле-пашня (`field_build.py`, 06.12, задача 8): суслоны `vp_fd_shock` ×4, овёс `vp_fd_oat` ×4, всходы `vp_fd_sprt` ×3, стерня `vp_fd_stub` ×3, комья `vp_fd_clod` ×3 |

Хвойные, папоротник, крапива, одуванчик, трава и кусты Poly Haven (`vp_conif*`, `vp_fern`, `vp_nettle`, `vp_dand`, `vp_gm*`, `vp_gb`, `vp_shrub2`, `vp_shrub3`, `vp_weed2`) — готовые модели, кодом не строятся.

**В окне Blender** (открыт `seneshal_flora.blend`), консоль Python:
```
import sys; sys.path.insert(0, r'C:\Seneshal\Assets\build'); import flora_build as FB
FB.run('patches')            # или несколько: FB.run('herbs', 'meadow')
FB.save()                    # прежний файл — копией в Assets_backup
```
**Фоном** (например, из замка через MCP):
```
blender -b --factory-startup "C:\Seneshal\Assets\seneshal_flora.blend" --python-expr "import sys; sys.path.insert(0, r'C:\Seneshal\Assets\build'); import flora_build as FB; FB.run('patches'); FB.save()"
```
Потом в замке: Outliner → Blender File → `seneshal_flora.blend` → Reload (или переоткрыть файл).

**Проверено 06.12.2026:** все шесть шагов на копии библиотеки (~10 с) дают геометрию всех 34 групп **один в один** как сейчас. Те же имена объектов, те же материалы, ни одного нового материала `.001`, сирот нет. Для сверки после правок: `FB.signature([...группы...])` до и после.

**Ручные правки после постройки** (повторяются сами, список — `TRIM` в flora_build.py): у `alder_2` срезается голая кора над листвой — 82 грани («палки над кронами», 06.12). Если что-то ещё правится руками после постройки, добавить сюда же, иначе пересборка это сотрёт.

## Ассеты (браузер ассетов → библиотека «Сенешаль»)
- Каталоги: «Растительность» → «Деревья», «Деревья поштучно», «Кусты», «Травы», «Пятна травы», «У воды», «Дорожное», «Наборы для рассева».
- 34 группы помечены как ассеты-коллекции (описание, метки, превью). Ещё 32 дерева из `vp_trees_all` помечены поштучно, чтобы ставить их руками на крупные планы.
- Пересборка образцов метки не снимает: объекты и коллекции остаются те же. Новые объекты (новая группа, новая порода) пометить:
  `blender -b --factory-startup "C:\Seneshal\Assets\seneshal_flora.blend" --python-expr "import sys; sys.path.append(r'C:\Seneshal\Assets\build'); import floralib as F; F.mark_all(); F.save()"` (описания — в `GROUPS` и `TREE_RU` в floralib.py).

## Как добавить породу или группу
1. Свою породу добавить в `tree_lib.SPECIES` и `tree_lib.SET`. Новую группу из готовых моделей — коллекцией-ребёнком `veg_protos` в файле растительности.
2. `FB.run('trees')` (или нужный шаг) → описание в `floralib.GROUPS` → `F.mark_all()` → превью (рендер в файле замка, порядок — документ проекта «библиотека растительности») → `FB.save()`.
3. В замке — перезагрузить библиотеку; новую группу поставить во вход рассева. Если она входит в наборы `vp_trees_all` / `vp_shrubs_all`, то добавить её и в `veg_place.TREE_G` / `SHRUB_G` замка: рассев сверяет наборы с этими списками и при расхождении остановится с подсказкой.

## Защита в файле замка
Старые копии функций постройки остались в текстах замка, но там они останавливаются с ошибкой, если `veg_protos` подключена ссылкой. Это `tree_lib.build`, `build_herbs`, `_coll`, `herb_lib.patches` (и `herb_lib.build` — через `tree_lib._coll`), `veg_lib.patches`, `veg_lib._protos` и `road_lib.stone_protos`. Править их там бесполезно: **главные копии — в `Assets\build`**.
Функции рассева, которые раньше пересобирали наборы, теперь только сверяют их с библиотекой: `veg_place._coll_of` (наборы `vp_trees_all` / `vp_shrubs_all` против `TREE_G` / `SHRUB_G`) и `road_lib.grass` (`vp_road_grass` против `GRASS['protos']`).

## Задача 4 — берег (06.12.2026)
- Скачано с Poly Haven (CC0, 2k, с согласия пользователя): `rock_moss_set_01`, `rock_moss_set_02`, `dead_tree_trunk_02`, `dry_branches_medium_01`. Исходные .blend — `Assets\downloads\polyhaven\`, текстуры — `Assets\textures\flora\<id>\` (пути относительные).
- Ивы (`tree_lib.SPECIES['willow']`): `fan` — стволы веером (раньше 2–3 толстых ствола перекрещивались и вблизи выглядели витым жгутом), `crook` 0.3 → 0.18; кора `bark_willow` светлее, глубже борозды. Остальные породы не изменились (порядок жребия прежний).
- Полоса намокания и тины (`shore_build._wet`) читает атрибуты экземпляра `wl` (вода над низом, м) и `wet_on`; камень, поставленный руками без них, — сухой.
- Превью новых групп `vp_nuphar`, `vp_rocks`, `vp_driftwood` не отрендерены (как и группы 3а).

## BlenderKit (06.12.2026, задача 6а)
- Аддон BlenderKit 3.21.9 поставлен в User Default (копия архива — `Assets\downloads\blenderkit\`), в Blender включён Allow Online Access. Бесплатные модели скачиваются без входа.
- `vp_bk_trees` **не входит** в `vp_trees_all`: рассев деревьев замка сверяет набор по именам и номерам (`veg_place._coll_of`, `TREE_G`) — добавлять туда вместе с правкой `TREE_G` в замке (задача 6б).
