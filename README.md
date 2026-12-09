# Ветка `unreal-blender` — код сцен и ассетов (Unreal и Blender)

Сторонние ассеты и кого указать в титрах — `CREDITS.md`.
Постоянная ветка со своей историей, без кода игры. Здесь хранятся генераторы и скрипты, которыми Claude строит сцены и ассеты для роликов и графики «Сенешаля»: Полянку в Unreal Engine 5.8 и замок Бендзин с библиотекой ассетов в Blender. Ход работ, решения и найденные ловушки — в документах проекта claude.ai «Размышления об игре» (названия начинаются с «Полянка — …» и «Замок Бендзин — …»).

Ветка заведена 08.12.2026 по просьбе автора, чтобы генераторы не терялись между тредами: облачная папка чата живёт только в своём треде.

## Что где

### `polyana/shtandart/` — штандарт Полянки (Python, запускается вне Unreal)
Генераторы мешей и текстур штандарта. Пишут OBJ/PNG в папку `std/` рядом со скриптом; дальше файлы кладутся в `C:\Polyana\Export\Standard\` и импортируются в Unreal (`polyana_import.py`).

- `std_mesh.py` — древко, перекладина, верёвки, латунь, первое полотнище (2 см).
- `std_tabs.py` — объёмные петли (сечение-«стадион», обхват перекладины), латунь без заклёпок.
- `std_tex.py` — первые свои текстуры штандарта (до герба художника).
- `std_cloth2.py`, `std_cloth3.py`, `std_cloth4.py` — первые варианты физической/отрисовочной сеток.
- `std_banner2.py` … `std_banner6.py` — варианты под текстуру художника. **Рабочий — `std_banner6.py`**: сетка с разрезами между нарисованными кистями, бахрома полосками от края, петли с физикой (закреплена полоса ±40° на верху перекладины), полотно с толщиной (лицо/изнанка/кромка), объёмные кисти, одинаковые UV у физической и отрисовочной сеток. Читает `T_MarchBanner_BC.tga` (путь в начале файла — поправить под себя) и `std/SM_Std_Tabs.obj` от `std_tabs.py`. Варианты 3–5 — неудачные (кисти «веером» и через тесьму ломали закрепление), оставлены для истории.
- `uvcheck.py` — проверка: попадает ли каждая вершина отрисовки в треугольник физической сетки по UV и насколько далеко в 3D.
- `flag_mesh.py`, `flag_tex.py`, `emb_tex.py`, `pole_tex.py` — первый флаг (до штандарта) и текстуры вышивки и древка.

Нужны `numpy`, `Pillow`, `scipy` (и `cairosvg`, `scikit-image` для текстур).

### `polyana/shater/` — шатёр барона и пол (Python, запускается вне Unreal)
- `tent_gen.py` — генератор шатра: физическая и отрисовочная сетки ткани (крыша 16 клиньев, стены со входом, полоса с фестонами), каркас (стойка, ступица, 16 спиц, оттяжки, колья), метки закреплений для переноса по положению (`SM_Tent_PinMarker`/`FreeMarker`, `HemMarker`/`NoHemMarker`). Пишет OBJ в папку из аргумента.
- `floor_mesh.py`, `floor_tex.py` — пол шатра: камышовая циновка и два ковра (геометрия и свои текстуры).
- `tent_ground.py` — поправка по рельефу для `tent_gen.py` (колья, концы оттяжек, петли низа, подвязки пол) и `floor_mesh.py` (пол ложится на землю). Файл высот задаёт переменная `TENT_GROUND` (JSON от `great-forest/tent_ground_gf.py`); без неё генераторы дают прежний ровный шатёр (проверено побайтно). Ткань от рельефа не зависит — низ стен уходит в землю на 3 см.
- `tent_ue.py` — в Unreal: текстуры художника, мастер `M_Tent_Cloth` и экземпляры, импорт сеток, ткань `CA_Tent`, пол, тестовые камеры.
- `blender_ue_bridge.py` — запасной канал к Unreal MCP через Python Blender, когда мост в Claude отвалился после перезапуска Unreal. С 09.12 не нужен — это делает пульт `polyana/tools/polyana_mcp`; оставлен запасным.
Закрепления ткани задаются НЕ номерами вершин (Unreal перенумеровывает их при импорте), а переносом по положению с меток (узел Selection, Transfer, Use3DSimMesh); кнопку Transfer нажимает `AgentNativeTools.RunDataflowNodeFunction`.

### `polyana/unreal-scripts/` — скрипты внутри Unreal
Лежат в проекте в `C:\Polyana\Unreal\Polyana\Saved\Scripts\` (там рабочие копии; здесь — снимок на 08.12.2026). Запускаются из Python Unreal (через MCP — `AgentPythonTools.run_python`). После перезапуска редактора: `sys.path.append('C:/Polyana/Unreal/Polyana/Saved/Scripts')`.

- `polyana_import.py` — импорт OBJ, материалы по имени слота (`MAT_MAP`), Nanite.
- `luzhok_scatter.py` — рассадка травы, ромашек и прочих растений по лужку.
- `luzhok_gust.py` — порывы ветра для ткани (`start()`/`stop()`, каждый кадр меняет `WindVelocity` у ChaosClothComponent).
- `luzhok_flight.py` — ключи камеры пролёта (`KEYS`, `build()`).
- `luzhok_render.py` — рендер Movie Render Queue (`render(...)`, `busy()`); параметр `level=` — для любого уровня.
- `pve_build_frame.py`, `pve_probe.py` — пробы PVE (редактор процедурной растительности).
- `RestartEditor.bat` — перезапуск редактора скриптом.
- `gf_ground_material.py` — материал земли «Великого леса» `M_GreatForest_Ground` из 8 сканов Megascans: основа (хвоя, сухая хвоя, подстилка) и каналы Mesh Terrain (Grass, Mud, Moss, Path), смешивание по картам высоты, мокрость в грязи. `build()` пересобирает граф целиком; ошибки компиляции смотреть через `MaterialTools.recompile` (MCP).
- `gf_capture.py` — снимки уровня, когда Unreal в фоне: `shoot(камера, w, h)` в одном вызове, `save(имя)` в другом (SceneCapture2D, PNG в `C:\Polyana\Renders\TerrainTest`).
- `gf_pcg_cover.py` — граф PCG напочвенного покрова `PCG_GF_Cover`: узел Query Mesh Partition (каналы земли) → у каждого растения свой семплер (8–30 точек/м²) → точка остаётся с вероятностью, равной каналу растения (Bilberry, Bracken, LadyFern, Herbs, Sedge, Bulrush, SwampGrass, GrassClumps; с 08.12 ещё Carpet — пучки травы лужка 120 точек/м², Cones — шишки, Twigs — обломки веток, Mushrooms — боровики) → поворот, масштаб, посадка, разрежение крупных → спавнер. Черника, орляк и рогоз (Megaplants) — спавнер обтянутых сеток с ветром (как в примере Epic `Wind_Example_PCG`), остальное (Megascans: кочедыжник, клевер, тундровая трава и пушица, болотная трава, злаки) — спавнер статичных сеток с весами. `build()` пересобирает граф; после пересборки — `cleanup_local(True)`, затем `generate_local(True)`.
- `gf_water_material.py` — свой материал воды болота `M_GF_SwampWater` (Substrate Single Layer Water): затухание и рассеяние считаются по настоящей толщине воды (у `Water_Material_Lake` на Mesh Terrain глубина выходила нулевой — дно было видно насквозь); тёмное «чайное» зеркало, слабая рябь; ряска — `TopMaterialOpacity` по карте `T_GF_Duckweed` (мировые XY) и тайлу `T_Duckweed_BC`. Нужен и старый узел `SingleLayerWaterMaterialOutput` — его ждёт шейдер трассировки лучей. `build(duckweed=True, ripples=True)`, `assign()`, `tune(Параметр=значение)` — поменять параметры без пересборки графа. Рябь (08.12): Custom-узел `GF_Ripples` — круги от всплесков по ячейкам 2,5 м (период и место — хеш, детерминированно от времени), наклон волны из таблицы `T_GF_RippleLUT`, где можно — по карте `T_GF_RippleSpawn`; параметры `Ripple*` (группа Ripples).
- `gf_bog_mist.py` — дымка над болотом: два `LocalFogVolume` (над водой и плотнее у дальнего края — прячет край участка). `build(density=…)`.
- `gf_far_shore.py` — камерное болото: лес вокруг болота (деревья из `gf_bank_trees.json` через `gf_props_place.py`, префикс `GF_FS_`), низкая подложка за краем участка, чистка предметов болота на новом берегу. Земля поднимается модификатором `GF_BogBanks` (копия `GF_CampSmooth`, текстура `T_GF_BogBanks`), после — Build Mesh Partitions и перегенерация покрова.
- `gf_props_place.py` — общий расстановщик предметов из JSON (сетка, x, y, z, поворот, масштаб XYZ, вид): `place(файл, префикс, папка)`, `clear(префикс)`. Болото — `gf_bog_props.json` (префикс `GF_B_`, папка `Bog`).
- `gf_camp_props.py` — обжитое место у костра: брёвна-сиденья дугой по обе стороны тропки шатёр → огонь (по склону, лучами), дрова (Firewood Pile Scan, CC-BY sixonetwo), колун и миски (Megascans), седло (Megascans), щит с волком у древка штандарта. Акторы `Camp_P_…`, папка `Camp/Props`; `place()`, `clear()`.
- `gf_water.py` — вода болота системой Water: `GF_WaterZone` + озеро `GF_SwampLake` (сплайн по берегу на уровне плана −1,25 м, без волн, без правки рельефа — ложе уже вырезано в земле), материал `MI_GF_SwampWater` от `Water_Material_Lake`. Воду не видно в SceneCapture — проверять рендером MRQ.
- `fire_test.py` — проба костра в `L_FireTest`: кострище, тренога, котелок, поленья, огонь Niagara Fluids (копия `Grid3D_Gas_Fire`, источник — поленья), мерцающий свет, ручная экспозиция, секвенция `LS_FireTest`. `tune_fire()` — материал объёма и параметры источника (печатает вызовы `NiagaraToolset_System.SetStackInputData`), затем `build()`.
- `gf_flora_refresh.py` — обновить покров «Великого леса» после пересчёта карт растений (09.12): `textures()` — переимпорт `T_GF_Flora*`, модификатор каналов, сохранить; затем Build Mesh Partitions; `pcg()` — перегенерировать `PCG_GF_Cover`.
- `gf_fire_shot.py` — крупный план костра под котелок для проверки огня рендером (09.12): камера `Cine_GF_Fire`, секвенция `LS_GF_Fire`, `heat(x)` — жар на акторе (User.FireHeat), `go(tag, heat)` — сохранить и отрендерить, `last(tag)` — кадр в `_preview`; в шапке — рабочие значения огня и компенсация смещения источника.
- `pot_rig.py` — котелок на треноге с физикой (09.12): цепь из 5 отрезков на шаровых шарнирах, дужка лежит в крюке, котелок на петле по оси проушин; `build(ground, yaw, tilt)` ставит раму, тела и шарниры (`tilt` — отвести и отпустить для проверки), `shot/go/frames` — проверка в лёгком уровне `L_PotTest`. Ставится и из `gf_camp_scene.campfire()`.
- `pot_swing.py` — заранее записанное качание котелка для роликов (09.12, не доделано): запись физики в режиме Simulate с толчком (`record`), перенос в секвенцию ключами (`bake`), `mode('playback'|'physics')` — выключить/вернуть физику тел.
- `fire_look.py` — вид огня (08.12, вторая доводка): рампа цвета и прозрачности по температуре в материале объёма, материал тлеющих углей и поленьев `M_Embers` (`MI_Coals`, `MI_CharredLogs`), угли `SM_Coals`; в конце — значения симуляции огня (`MASTER_PARAMS` через `SetNiagaraParameter`, `SOURCE_INPUTS`) и искр `NS_Campfire_Sparks`.
- `gf_camp_scene.py` — сцена стоянки на «Великом лесе»: штандарт у шатра (между оттяжками, лицом по ветру), костёр с треногой перед входом шатра (тренога и котелок — `pot_rig.build`), источник ветра для растений, закат, общий план `LS_GF_Wide` (10 с, камера с СВ). Перед рендером — `luzhok_gust.start()` (порывы для ткани).
- `gf_place_rocks.py` — валуны по `gf_rocks.json`: меш по размеру (4 скана Megascans), масштаб по радиусу, посадка в землю на заданную долю высоты, наклон; камень лягушки — макушкой на заданной высоте над водой. Папка `Forest/Rocks`.
- `gf_forest_trees.py` — лес по плану: деревья `great_forest_plan.json` (158) из Megaplants — Baltic Pine A–D, Norway Spruce A–D, Dead Pine A–E, Black Alder, Goat Willow, Silver Birch; ассет и масштаб по виду и толщине ствола, основание по высоте плана, случайный поворот и наклон с постоянным зерном. `plant(виды)`, `clear(вид)`; акторы `GF_T_<вид>_<номер>`, папки `Forest/Trees/<вид>` (первые 10 исполинов — `GF_Pine_00…09`, ставились раньше).
- `gf_deadwood_place.py` — валежник по `gf_deadwood.json` (считает `great-forest/gf_deadwood.py`): брёвна плана из кусков скана Megascans Fallen Log (растянуты вдвое вдоль ствола, наклон по рельефу между соседними кусками), кучи хвороста Fallen Pine Branches; акторы `GF_D_…`, папка `Forest/Deadwood`.
- `gf_understory_place.py` — подлесок по `gf_understory.json` (считает `great-forest/gf_understory.py`): лещина, подрост сосны, молодые ели, ива у берега; акторы `GF_U_…`, папки `Forest/Understory/<вид>` и `CampEdge`.

### `polyana/campfire/` — реквизит костра (фоновый Blender)
Рабочие копии — `C:\Polyana\Blender\scripts\`, выход — `C:\Polyana\Export\Campfire\`.

- `tripod_gen.py` — тренога из трёх жердей с обвязкой, цепь и крюк → `SM_Tripod.obj`.
  С 09.12 ещё части для физики: `SM_TripodFrame` (без цепи, с кольцом под обвязкой), `SM_ChainSeg` и `SM_ChainSegHook` (по 4 звена, начало координат в точке подвеса).
- `firelogs_gen.py` — поленья «шалашом» → `SM_FireLogs.obj`: видимые дрова и источник огня Niagara Fluids (в Unreal нужен CPU access).
- `firelogs_low_gen.py` — низкая «звёздочка» для готовки (обычный Python, 08.12): `SM_FireLogsLow.obj` (5 поленьев лучами + сучья накрест, высота ~12 см, слот BurntWood → `MI_CharredLogs`) и `SM_FireSourceLow.obj` — источник огня только из середины кладки (радиус 9 см; ядро 5 см с густой сеткой — частицы выбираются по треугольникам, поэтому жар сильнее к центру, «конусом»). У дров, углей и кострища в Unreal столкновения выключены: огонь Niagara Fluids считает их оболочки твёрдыми.
- `coals_gen.py` — ~60 комков углей в круге R 24 см → `SM_Coals.obj`.
- `fire_ramps.py` — рампы `T_Fire_Blackbody.png` и `T_Fire_TempOpacity.png` (numpy + Pillow, обычный Python).
- `seatlog_gen.py` — брёвна-сиденья (обычный Python): сбег, изгиб, неровность коры, торцы срублены клином → `SM_SeatLog_A.obj` (2 м, Ø 32 см), `SM_SeatLog_B.obj` (1,8 м, Ø 29 см); слоты Bark (кора Baltic Pine из Megaplants, тайл 1 м) и LogEnd. Unreal: `/Game/Polyana/Props/Campfire/`.
- `shield_gen.py` — щит с волком по картам художника: контур из альфы `Face_BC`, 60 × 82 см, выгиб, толщина 2 см; слоты Face / Back (зеркально) / Edge (кожа, тайл 20 см) → `SM_Shield_Wolf.obj`. В OBJ v отсчитывается снизу (v = 1 − v картинки). Unreal: `/Game/Polyana/Props/Shield/`, материалы от `M_Banner_PBR`.

### `polyana/great-forest/` — рельеф и покрытие «Великого леса» (Python + numpy, фоновый Blender)
Рабочие копии — `C:\Polyana\Blender\scripts\`. Запуск: `blender.exe -b --factory-startup --python <скрипт>`. Оси плана: +X — север, +Y — восток (болото), метры, начало — центр поляны.

- `great_forest_plan.py` — план локации 80×80 м (поляна, стоянка, проход к воде, валун, тропа, брёвна, камни, деревья) и функция высот `heights(X, Y, trees)`. **Шум отсчитывается от минимума переданной сетки** — точные высоты только на полной сетке `grid()`. `great_forest_plan_v3.py` — прошлая версия.
- `great_forest_build.py` — сетка в Blender, экспорт `SM_GreatForest_Ground.obj` и `great_forest_plan.json` (деревья с высотами, контрольные точки) в `C:\Polyana\Export\Terrain`. **Импорт OBJ в Unreal зеркалит X**, поэтому меш пишется с X = −X и обратным обходом граней (`GF_MIRROR_X=1`, по умолчанию) — в Unreal земля в осях плана (проверено по точкам PCG, 08.12).
- `great_forest_masks.py` — маски каналов покрытия `T_GF_Masks.png` (2048², R Grass, G Mud, B Moss, A Path; столбец = X, строка = Y) и цветное превью. В Unreal их пишет в каналы модификатор Texture Patch. Мох вокруг валунов — по `gf_rocks.json`.
- `great_forest_flora.py` — наш алгоритм точечных объектов и карты растений: валуны (камень лягушки, 4 у края поляны, ~34 в лесу, часть с «спутниками», утопленность 20–50 %) → `gf_rocks.json`; карты `T_GF_Flora.png` (R черника, G орляк, B кочедыжник, A травы прогалины) и `T_GF_Flora2.png` (R осока-кочки, G рогоз на мелководье, B болотная трава, A злаки) — доля точек семплера PCG; берег — полоса ~10 м от уреза, по глубине воды из высот плана; исключения: стоянка, тропа, подход, проход к воде, вода, стволы, брёвна, валуны, вытоптанные места из `gf_clear_spots.json` (кострище; круги x, y, r в метрах плана — файл лежит рядом с выходом, `C:\Polyana\Export\Terrain`). С 08.12 стоянка вырезается только до 4,9 м (площадка до кольев); склон после подсыпки (r 4,9–10,5 м) зарастает злаками, черникой и редким орляком; тропка от входа шатра к костру. Скрипт пересчитывает и `gf_rocks.json` (детерминированно). Третья карта `T_GF_Flora3.png` (с 08.12): R нижний ковёр травы (пучки лужка), G шишки, B обломки веток, A грибы — каналы Carpet, Cones, Twigs, Mushrooms.
- `gf_camp_smooth.py` — сглаживание «пьедестала» стоянки без пересборки земли: только засыпка под краем площадки (склон 9–18°, шум, мягкая подошва, ровная полочка под костром) → 16-битная карта поправки высот `T_GF_CampSmooth.png` (патч 24×24 м с центром в центре стоянки, 5 см/пиксель, 1,0 = 200 см). В Unreal — актор `GF_CampSmooth` с `TexturePatchModifier` (канал высоты, Additive). `ground_on(X, Y)` — точные высоты построенной земли в любых точках (расчёт на сетке сборки + билинейный перенос).
- `gf_water_maps.py` — карты воды: `T_GF_Duckweed.png` (где ряска: у берега, на мелководье, островами; чисто у камня лягушки и у спуска) и `T_Duckweed_BC.png` (тайл 45 см: округлые листочки 2–4 мм кучками, ~60 % покрытия).
- `gf_ripple_lut.py` — таблица ряби `T_GF_RippleLUT.png` (16 бит, 1024 × 1024): наклон поверхности по радиусу и времени для точечного всплеска (линейные капиллярно-гравитационные волны, вязкое затухание); малый и крупный всплеск, у каждого резкий и гладкий (для дальних планов) вариант. Без мипов.
- `gf_ripple_spawn.py` — карта `T_GF_RippleSpawn.png`: где могут быть круги (открытая вода глубже 6 см, не у берега и предметов, не на ряске; R) и доля крупных по глубине (G). Вход — высоты лучей из Unreal по участку болота (сетка 25 см) и карта ряски.
- `gf_bog_banks.py` — камерное болото: берега поднимаются из воды за Y 30 м и за X ±22 м (болото ~44 × 18 м), кромка неровная, мелководье у кромки, кочки → `T_GF_BogBanks.png` (16 бит, прибавка высоты, 1.0 = 200 см) и деревья берега `gf_bank_trees.json` (ольха и ива у воды, ель, сосна, берёза вглубь, тёмная стена ели за краем участка).
- `gf_bog_props.py` — наш алгоритм болота: сухостой в глубине (Dead Pine Megaplants, Megascans Dead Tree; дальше от берега гуще), коряги и пни на мелководье (Dead Tree Root, Broken Stump), ветки на воде (Dead Branches), затопленные стволы от берега в воду (куски Fallen Log, наклон по соседям) → `gf_bog_props.json`.
- `gf_deadwood.py` — валежник: брёвна плана (`LOGS`) кусками скана Fallen Log, кучи хвороста у вершин брёвен и в лесу (вдали от троп, стоянки, стволов, валунов); высоты — `gf_camp_smooth.ground_on` → `gf_deadwood.json`.
- `gf_understory.py` — наш алгоритм подлеска: кандидаты по сетке 1,6 м с разбросом, вероятность по зонам и куртинам (к краю мира гуще), исключения (поляна, тропа, подход, проход к воде, костёр, стволы, валуны, брёвна, линии камер), низкие кусты по бокам стоянки (не в секторе входа и подхода); высоты — `gf_camp_smooth.ground_on` + подсыпка → `gf_understory.json`.
- `terrain_gen.py` — первая черновая земля 25×35 м (для проб Mesh Terrain).
- `tent_ground_gf.py` — сетка высот земли под шатром на стоянке (10×10 м, шаг 5 см, в локальных осях шатра: центр (−3; −1,5), поворот 65°, уровень площадки 27,9 см) → `C:\Polyana\Export\Tent_GF\tent_ground.json`. Считает по полной сетке плана.

### `polyana/agent-tools/` — плагин Unreal AgentTools (свои инструменты MCP)
Снимок исходников плагина `C:\Polyana\Unreal\Polyana\Plugins\AgentTools` (без Binaries/Intermediate/AutoSDK). Описание инструментов — `Content/readme.md`.

- `Content/python/agent_tools/toolsets/` — Python-наборы: `run_python`, узлы и экспорт PVE, помощники интерфейса.
- `Source/AgentToolsNative/` — C++: команды редакторов ассетов и ответы на модальные диалоги, экспорт PVE без кликов, кнопки узлов Dataflow, инструменты режимов редактора (`AgentModeTools.cpp`: Mesh Terrain, Моделирование и др.), пункты меню без кликов (`AgentMenuTools.cpp`: `ListMenuEntries`, `ExecuteMenuEntry` — например, Build Mesh Partitions из меню `LevelEditor.MainMenu.Build`), локальные значения входов Niagara (`AgentNiagaraTools.cpp`: `ListNiagaraParameters`, `SetNiagaraParameter` — в том числе сводка GPU-эмиттеров Niagara Fluids, недоступная `NiagaraToolset_System`; `ResetNiagaraSystem` — перезапуск всех экземпляров системы так же, как после Apply в редакторе Niagara; `ListNiagaraDataInterfaces` / `SetNiagaraDataInterfaceProperty` — свойства интерфейсов данных внутри системы, например `RigidMeshCollisionQuery` модуля FindColliders).
- `Tools/` — пересборка модуля (`RebuildAndRestart.bat`, запускать при закрытом Unreal с новой консолью).

### `polyana/tools/` — запуск и связь (Windows, `C:\Polyana\Tools\`)
Рабочие копии — `C:\Polyana\Tools\` на компьютере автора (здесь — снимок на 09.12.2026). Подробности и проверки — документы проекта «Полянка — запуск одной кнопкой «ЖМИ СЮДА»» и «Полянка — пульт polyana, Unreal без моста через Blender».

- `polyana_mcp/server.py` — пульт «polyana», свой MCP-сервер для приложения Claude (запись `polyana` в `claude_desktop_config.json`: `uv run --script C:\Polyana\Tools\polyana_mcp\server.py`; зависимости в шапке файла, `mcp` закреплён на версии 1). Инструменты: `unreal_status`, `unreal_start`, `unreal_stop(save, force)`, `unreal_log(lines, filter, crash)` — Unreal как программа, без Blender; `list_toolsets` / `describe_toolset` / `call_tool` — пересылка в Unreal MCP с переподключением (после перезапуска Unreal не надо перезапускать Claude); `claude_restart`, `agenttools_rebuild`. Журнал — `polyana_mcp.log` рядом.
- `perezapusk_claude.ps1` — перезапуск приложения Claude (Store) без человека: `-Mode restart|start`, `-Delay N`; закрывает (в трей → принудительно, с мостами), открывает до 3 попыток, через 2 мин пишет, какие мосты и порты поднялись. Запускать через WMI (`Invoke-CimMethod Win32_Process Create`), чтобы скрипт пережил закрытие Claude. Журнал — `perezapusk_claude.log`.
- `Zapusk_Unreal_Blender_Claude.bat` — кнопка «ЖМИ СЮДА» на рабочем столе: Unreal → Blender → Claude, ожидание портов 8000 и 9876.
- `yarlyk_v_centr.ps1` — создать ярлык «ЖМИ СЮДА» и поставить в центр рабочего стола.
- `avtotest_zapuska.ps1` — автотест кнопки: закрыть Unreal и Blender, «нажать» ярлык, 15 мин журнала.
- `vyklyuchit_vsyo.ps1` — закрыть Unreal и Blender и выключить компьютер (не выключает, если что-то не закрылось).

### `zamok/assetlib/` — библиотека ассетов и растительности (Blender)
Код сборки своей библиотеки ассетов (`C:\Seneshal\Assets\seneshal_assets.blend`) и растительности; рабочие копии — в `C:\Seneshal\Assets\build\` (здесь — снимок на 08.12.2026). Запускаются в Blender (через Blender MCP). Описание ассетов — документ «Замок Бендзин — своя библиотека ассетов (05.12.2026)», растительность — `FLORA.md`.

## Как пополнять
Новый генератор или правка — коммит в эту ветку (`git -c push.negotiate=true push origin unreal-blender`). Рабочие копии на компьютере автора остаются главными для запуска; ветка — хранилище и история.
