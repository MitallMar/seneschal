# floralib.py — библиотека растительности «Сенешаль»: метки ассетов, каталоги, превью.
#
# Файл библиотеки: C:\Seneshal\Assets\seneshal_flora.blend (вынесен из замка 06.12.2026).
# Внутри — коллекция veg_protos и 34 группы vp_* (образцы для рассева), текстуры — Assets\textures\flora.
# Замок берёт veg_protos ССЫЛКОЙ; рассев (valley_veg_*) читает группы vp_* входом модификатора.
#
# ВАЖНО: имена коллекций и объектов не менять — ссылки из замка и код рассева ищут их по имени.
#
# Запуск (фоном, без открытия окна):
#   blender -b --factory-startup "C:\Seneshal\Assets\seneshal_flora.blend" --python-expr
#     "import sys; sys.path.append(r'C:\Seneshal\Assets\build'); import floralib as F; F.mark_all(); F.save()"
# Каталоги в blender_assets.cats.txt дописывает F.update_cats() (можно из любого Blender).
# Превью рендерятся в файле замка (временная сцена, образцы рядком) в build\previews\flora\.

import bpy, os

ASSETS = r'C:\Seneshal\Assets'
PREV = os.path.join(ASSETS, 'build', 'previews', 'flora')
CATS_FILE = os.path.join(ASSETS, 'blender_assets.cats.txt')
AUTHOR = "Сенешаль (Claude)"
LICENSE = "Свои модели; модели и текстуры Poly Haven — CC0"

CATS = {
    "Растительность":                     "6f1d1c3e-0a51-4c8e-9d3a-5a1e00000100",
    "Растительность/Деревья":             "6f1d1c3e-0a51-4c8e-9d3a-5a1e00000101",
    "Растительность/Деревья поштучно":    "6f1d1c3e-0a51-4c8e-9d3a-5a1e00000102",
    "Растительность/Кусты":               "6f1d1c3e-0a51-4c8e-9d3a-5a1e00000103",
    "Растительность/Травы":               "6f1d1c3e-0a51-4c8e-9d3a-5a1e00000104",
    "Растительность/Пятна травы":         "6f1d1c3e-0a51-4c8e-9d3a-5a1e00000105",
    "Растительность/У воды":              "6f1d1c3e-0a51-4c8e-9d3a-5a1e00000106",
    "Растительность/Дорожное":            "6f1d1c3e-0a51-4c8e-9d3a-5a1e00000107",
    "Растительность/Наборы для рассева":  "6f1d1c3e-0a51-4c8e-9d3a-5a1e00000108",
}

D, K, T, P, W, R, S = ("Растительность/Деревья", "Растительность/Кусты", "Растительность/Травы",
                       "Растительность/Пятна травы", "Растительность/У воды", "Растительность/Дорожное",
                       "Растительность/Наборы для рассева")

# группа: (каталог, описание, метки)
GROUPS = {
    "vp_tr_dry":      (D, "Деревья сухих мест: дуб ×3, берёза ×3. Свои породы (tree_lib), ранняя осень, 17–19 м.", ["дерево", "лиственное", "сухое место", "своё"]),
    "vp_tr_wet":      (D, "Деревья у воды: ольха ×3, ива ×3, ива-«голова» (обрезанная) ×2. Свои породы, ранняя осень.", ["дерево", "лиственное", "у воды", "своё"]),
    "vp_conif":       (D, "Ель и сосна взрослые ×6, 14–20 м (Poly Haven fir_tree_01, pine_tree_01).", ["дерево", "хвойное", "Poly Haven"]),
    "vp_conif_young": (D, "Ель и сосна молодые ×6, 6–11 м (Poly Haven, сеянцы).", ["дерево", "хвойное", "молодое", "Poly Haven"]),
    "vp_trees":       (D, "Лиственные деревья первой версии (tree_0…5) ×6, 11–16 м.", ["дерево", "лиственное", "старая версия"]),
    "vp_sh_dry":      (K, "Кусты сухих мест: лещина ×2, терновник ×2. Свои.", ["куст", "сухое место", "своё"]),
    "vp_sh_wet":      (K, "Ивняк-лозняк у воды ×3, 4–6 м. Свой.", ["куст", "у воды", "своё"]),
    "vp_shrubs":      (K, "Кусты первой версии (shrub_0…2, бурьян) и куст Poly Haven shrub_02 ×4 — всего 8.", ["куст", "старая версия"]),
    "vp_shrub2":      (K, "Куст Poly Haven shrub_02, сухой, 1–1.8 м ×4.", ["куст", "Poly Haven"]),
    "vp_patch_tall":  (P, "Пятна высокой травы ~3 × 3 м, высота ~0.8 м ×4.", ["трава", "пятно"]),
    "vp_patch_mtall": (P, "Пятна луговой травы средне-высокой, 4–7 м, высота ~1.3 м ×6.", ["трава", "пятно", "луг"]),
    "vp_patch_mlow":  (P, "Пятна луговой травы низкой, 2.5–3.5 м, высота ~0.7 м ×5.", ["трава", "пятно", "луг"]),
    "vp_patch_short": (P, "Пятна короткой травы ~2.5 м, высота ~0.3 м ×3.", ["трава", "пятно"]),
    "vp_gm1":         (T, "Трава Poly Haven grass_medium_01 — кустики разной высоты ×17.", ["трава", "Poly Haven"]),
    "vp_gm2":         (T, "Трава Poly Haven grass_medium_02 ×5.", ["трава", "Poly Haven"]),
    "vp_gb":          (T, "Бермудская трава Poly Haven: сухая, примятая, средняя ×21.", ["трава", "сухая", "Poly Haven"]),
    "vp_h_cocksfoot": (T, "Ежа сборная ×4. Своя.", ["трава", "луг", "своё"]),
    "vp_h_timothy":   (T, "Тимофеевка ×3. Своя.", ["трава", "луг", "своё"]),
    "vp_h_bent":      (T, "Полевица ×3. Своя.", ["трава", "луг", "своё"]),
    "vp_h_clover":    (T, "Клевер ×4. Свой.", ["трава", "луг", "своё"]),
    "vp_h_plantain":  (T, "Подорожник ×3. Свой.", ["трава", "у дороги", "своё"]),
    "vp_h_dry":       (T, "Сухие стебли трав (сухостой) ×4. Свои.", ["трава", "сухая", "своё"]),
    "vp_nettle":      (T, "Крапива Poly Haven ×6.", ["трава", "сорная", "Poly Haven"]),
    "vp_dand":        (T, "Одуванчик Poly Haven ×5.", ["трава", "цветы", "Poly Haven"]),
    "vp_weed2":       (T, "Низкий сорняк Poly Haven weed_plant_02 ×5.", ["трава", "сорная", "Poly Haven"]),
    "vp_shrub3":      (T, "Травянистый кустик с соцветиями Poly Haven shrub_03 ×4, 0.3–0.4 м.", ["трава", "цветы", "Poly Haven"]),
    "vp_fern":        (T, "Папоротник Poly Haven fern_02 ×4.", ["трава", "лес", "Poly Haven"]),
    "vp_reed":        (W, "Тростник ×8: куртины ×4 (~2.5 м), низкий у уреза ×2 (1–1.7 м), с сухими и сломанными стеблями ×2. Свой.", ["у воды", "своё"]),
    "vp_cattail":     (W, "Рогоз ×5, ~1.9 м: обычный ×3, густой с початками ×1, осенний (желтеет, листья надломлены) ×1. Свой.", ["у воды", "своё"]),
    "vp_sedge":       (W, "Осока ×7: кочка дугой ×3 (~0.8 м), кочка с ветошью ×2, высокая с колосками ×2 (0.8–1.3 м). Своя.", ["у воды", "своё"]),
    "vp_sh_berry":    (K, "Ягодные кусты, ранняя осень: боярышник ×2 (3.5–5.5 м, красные ягоды), шиповник ×3 (1.4–2.4 м, плоды). Свои (tree_lib).", ["куст", "ягоды", "своё"]),
    "vp_tr_rowan":    (D, "Рябина ×2, 6–9 м, оранжевые гроздья. Своя порода (tree_lib).", ["дерево", "ягоды", "своё"]),
    "vp_bk_trees":    (D, "Деревья BlenderKit (royalty-free, Andrei Petrukovich): ива белая 15.7 м (полная и прореженная — листва 0.5), берёза повислая 18 м (желтизна прядями и пожелтевшая). У камер в замке — вместо своих ив и берёз.", ["дерево", "лиственное", "BlenderKit"]),
    "vp_nuphar":      (W, "Кубышка жёлтая — пятна плавающих листьев ×5 (1.6–4.6 м), ранняя осень: часть листьев желтеет, редкие цветы и коробочки. Своя (shore_build).", ["у воды", "на воде", "своё"]),
    "vp_rocks":       (W, "Валуны Poly Haven: rock_moss_set_01 ×6 (с мхом) и rock_moss_set_02 ×7 (серые), 2k, 1–3.4 м, низ на нуле. Полоса намокания и тины — атрибуты экземпляра wl, wet_on.", ["камень", "у воды", "Poly Haven"]),
    "vp_driftwood":   (W, "Плавник Poly Haven: ствол dead_tree_trunk_02 4 м (LOD0) и сухие ветки dry_branches_medium_01 ×3, 2k. Полоса намокания — атрибуты wl, wet_on.", ["дерево", "плавник", "у воды", "Poly Haven"]),
    "vp_road_grass":  (R, "Трава у дороги — смесь grass_medium_01/02 ×11.", ["трава", "у дороги"]),
    "vp_road_stones": (R, "Камешки на дороге ×12.", ["камень", "у дороги"]),
    "vp_f_plants":    (T, "Цветы и разнотравье ранней осени ×36: пижма, тысячелистник, ромашка непахучая, цикорий, конский щавель, иван-чай, чертополох, репейник, колючник бесстебельный, чабрец, скабиоза, колокольчик — по 3 варианта. Свои (flower_build).", ["цветы", "луг", "осень", "своё"]),
    "vp_fl_meadow":   (P, "Куртины луговых цветов ×15: пижма, тысячелистник, ромашка, цикорий, щавель, иван-чай — гнёзда по 2–12 растений, 0.3–1.2 м.", ["цветы", "пятно", "луг", "своё"]),
    "vp_fl_ruderal":  (P, "Куртины сорняков у дорог и стен ×8: чертополох, репейник, пижма, щавель.", ["цветы", "пятно", "у дороги", "своё"]),
    "vp_fl_dry":      (P, "Куртины сухого луга на известняке ×10: колючник, чабрец, скабиоза, колокольчик, тысячелистник.", ["цветы", "пятно", "сухой луг", "своё"]),
    "vp_e_plants":    (T, "Мелочи у стен и дорог ×6: крапива ×3 (куст 0.6–1.3 м, зубчатые листья крест-накрест, серёжки, нижние листья желтеют), спорыш ×3 (плоская розетка 0.3–0.9 м). Свои (edge_build, 06.12).", ["трава", "у стен", "у дороги", "своё"]),
    "vp_e_nettle":    (P, "Куртины крапивы ×8, 1.4–3.4 м: крапива гнездом, по краю лопух (репейник), сухие стебли, мелкая крапива — бурьян у углов стен и выходов.", ["пятно", "крапива", "у стен", "своё"]),
    "vp_e_wayside":   (R, "Притоптанный ковёр обочин ×6, 0.9–1.8 м: подорожник (приплюснут), спорыш, клевер, мелкая трава.", ["пятно", "обочина", "у дороги", "своё"]),
    "vp_e_wayplants": (R, "Гнёзда подорожника и спорыша ×6, 0.25–0.5 м — на горб между колеями.", ["пятно", "колея", "у дороги", "своё"]),
    "vp_e_hay":       (S, "Стога на жерди ×4, 4.5–5.2 м (с шестом до 6 м): подстилка из жердей, пригнёт крест-накрест; e_hay_3 — старый, потемневший.", ["стог", "покос", "сено", "своё"]),
    "vp_fd_shock":    (S, "Суслоны ×4, ~1.3 м: 10–14 снопов шалашиком, сверху шапка колосьями вниз; fd_shock_3 — потемневший. Поле, стерня (field_build, 06.12).", ["суслон", "поле", "сноп", "своё"]),
    "vp_fd_oat":      (S, "Неубранный овёс, пятна 1.6 м ×4: стебли 0.75–1 м с метёлками.", ["поле", "овёс", "своё"]),
    "vp_fd_sprt":     (S, "Озимые всходы, пятна 1.6 м ×3: щётка ростков 4–10 см.", ["поле", "всходы", "своё"]),
    "vp_fd_stub":     (S, "Стерня после серпа, пятна 1.6 м ×3: срезы 8–25 см, солома, сорняки.", ["поле", "стерня", "своё"]),
    "vp_fd_clod":     (S, "Комья пашни, пятна 1.6 м ×3.", ["поле", "пашня", "своё"]),
    "vp_trees_all":   (S, "Все деревья (32) — набор, из которого рассев valley_veg_trees берёт деревья.", ["дерево", "набор"]),
    "vp_shrubs_all":  (S, "Все кусты (15) — набор, из которого рассев valley_veg_shrubs берёт кусты.", ["куст", "набор"]),
}

BK_RU = {  # деревья BlenderKit (vp_bk_trees), 06.12.2026
    "bk_white_willow": ("Ива белая, полная листва (для крупных планов)", ["у воды", "ива"]),
    "bk_white_willow_light": ("Ива белая, листва прорежена до 0.5 (рассев у камер — быстрее рендер)", ["у воды", "ива", "облегчённое"]),
    "bk_silver_birch": ("Берёза повислая, ранняя осень — желтизна прядями", ["берёза", "осень"]),
    "bk_silver_birch_b": ("Берёза повислая, заметно пожелтевшая", ["берёза", "осень"]),
}

TREE_RU = [  # (начало имени, название, метки)
    ("fir_sapling", "Ель молодая (Poly Haven)", ["хвойное", "молодое", "Poly Haven"]),
    ("pine_sapling", "Сосна молодая (Poly Haven)", ["хвойное", "молодое", "Poly Haven"]),
    ("fir_tree", "Ель (Poly Haven)", ["хвойное", "Poly Haven"]),
    ("pine_tree", "Сосна (Poly Haven)", ["хвойное", "Poly Haven"]),
    ("rowan", "Рябина, своя порода", ["лиственное", "ягоды", "своё"]),
    ("oak", "Дуб, своя порода", ["лиственное", "сухое место", "своё"]),
    ("birch", "Берёза, своя порода", ["лиственное", "сухое место", "своё"]),
    ("alder", "Ольха, своя порода", ["лиственное", "у воды", "своё"]),
    ("willow", "Ива, своя порода", ["лиственное", "у воды", "своё"]),
    ("pollard", "Ива-«голова» (обрезанная), своя", ["лиственное", "у воды", "своё"]),
    ("tree_", "Лиственное дерево первой версии", ["лиственное", "старая версия"]),
]


def _get(coll, name):
    for x in coll:
        if x.name == name and x.library is None:
            return x
    return None


def set_preview(idb, png):
    if not os.path.exists(png):
        return False
    im = bpy.data.images.load(png, check_existing=False)
    w, h = im.size
    px = [0.0] * (w * h * 4)
    im.pixels.foreach_get(px)
    pv = idb.preview_ensure()
    pv.image_size = (w, h)
    pv.image_pixels_float.foreach_set(px)
    try:
        pv.is_image_custom = True
    except Exception:
        pass
    bpy.data.images.remove(im)
    return True


def mark(idb, cat, desc, tags):
    if idb.asset_data is None:
        idb.asset_mark()
    ad = idb.asset_data
    ad.catalog_id = CATS[cat]
    ad.description = desc
    for t in list(ad.tags):
        ad.tags.remove(t)
    for t in tags:
        ad.tags.new(t, skip_if_exists=True)
    ad.author = AUTHOR
    ad.license = LICENSE


def ensure_scene():
    """в файле библиотеки — сцена flora с veg_protos (исключена из слоя: образцы стоят в нуле один в другом)"""
    sc = bpy.data.scenes.get("flora") or (bpy.data.scenes[0] if bpy.data.scenes else bpy.data.scenes.new("flora"))
    vp = _get(bpy.data.collections, "veg_protos")
    if vp and vp.name not in sc.collection.children:
        sc.collection.children.link(vp)
    for vl in sc.view_layers:
        lc = vl.layer_collection.children.get("veg_protos")
        if lc:
            lc.exclude = True
    return sc


def mark_all(prev=PREV):
    """метки, описания, каталоги и превью: 34 группы + деревья поштучно"""
    out = {"groups": 0, "trees": 0, "no_preview": []}
    ensure_scene()
    for name, (cat, desc, tags) in GROUPS.items():
        c = _get(bpy.data.collections, name)
        if c is None:
            out["no_preview"].append("НЕТ " + name)
            continue
        mark(c, cat, desc, tags)
        if not set_preview(c, os.path.join(prev, name + ".png")):
            out["no_preview"].append(name)
        out["groups"] += 1
    ta = _get(bpy.data.collections, "vp_trees_all")
    for o in (ta.objects if ta else []):
        ru, tags = next(((r, t) for k, r, t in TREE_RU if o.name.startswith(k)), ("Дерево", []))
        desc = f"{ru}, высота ~{o.dimensions.z:.0f} м, крона ~{max(o.dimensions.x, o.dimensions.y):.0f} м. Ставить вручную (крупные планы)."
        mark(o, "Растительность/Деревья поштучно", desc, ["дерево"] + tags)
        if not set_preview(o, os.path.join(prev, "trees", o.name + ".png")):
            out["no_preview"].append(o.name)
        out["trees"] += 1
    bk = _get(bpy.data.collections, "vp_bk_trees")
    for o in (bk.objects if bk else []):
        ru, tags = BK_RU.get(o.name, ("Дерево BlenderKit", []))
        desc = f"{ru}, высота ~{o.dimensions.z:.0f} м, крона ~{max(o.dimensions.x, o.dimensions.y):.0f} м. BlenderKit, Andrei Petrukovich (royalty-free)."
        mark(o, "Растительность/Деревья поштучно", desc, ["дерево", "лиственное", "BlenderKit"] + tags)
        if not set_preview(o, os.path.join(prev, "trees", o.name + ".png")):
            out["no_preview"].append(o.name)
        out["trees"] += 1
    print("floralib.mark_all:", out)
    return out


def update_cats(path=CATS_FILE):
    """дописать каталоги растительности в blender_assets.cats.txt (что уже есть — не трогать)"""
    txt = open(path, encoding="utf-8").read()
    add = []
    for p, uid in CATS.items():
        if uid not in txt:
            add.append(f"{uid}:{p}:{p.replace('/', '-')}")
    if add:
        with open(path, "a", encoding="utf-8") as f:
            if not txt.endswith("\n"):
                f.write("\n")
            f.write("\n".join(add) + "\n")
    return add


def save():
    bpy.ops.wm.save_mainfile(compress=True)
    print("floralib.save:", bpy.data.filepath, round(os.path.getsize(bpy.data.filepath) / 1048576, 1), "MB")
