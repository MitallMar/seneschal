# gf_flora_refresh.py — обновить покров «Великого леса» после пересчёта карт растений (09.12.2026).
# Карты считает great_forest_flora.py (в облаке или фоновым Blender) → C:/Polyana/Export/Terrain/T_GF_Flora*.png.
# textures() — переимпорт карт растений и маски грунта в /Game/Polyana/Terrain/Masks (sRGB выкл., VectorDisplacementmap, без мипов),
#              модификатор GF_TexturePatch_Channels перечитывает текстуры, сохранить.
#              ВАЖНО: сразу после переимпорта модификатор читает ещё старые данные (текстура компилируется асинхронно) —
#              отдельным вызовом через несколько секунд ещё раз reread(), потом Build Mesh Partitions.
# pcg(box)   — перегенерировать покров. С 09.12 (вечер) покров разбит на ячейки 8×8 м (PCGWorldActor.partition_grid_size 800,
#              у PCG_GF_Cover is_component_partitioned): box=(xmin, ymin, xmax, ymax) в см — пересеять только ячейки,
#              которые его задевают (стоянка — 4 ячейки, секунды); box=None — весь лес (~1 мин на переднем плане).
#              Окно Unreal держать на переднем плане: в фоне редактор делает 1,5–3 кадра/с, и PCG почти стоит.
#              Повторно не вызывать, пока идёт: новый вызов отменяет идущую генерацию. Весь лес: ~50 с, 153 тыс. экземпляров (09.12г).
# cells(box) — список (ячейка, локальный PCG-компонент); count(box) — число экземпляров в ячейках.
# Между textures() и pcg() — Build Mesh Partitions (AgentNativeTools.ExecuteMenuEntry, меню LevelEditor.MainMenu.Build).
import unreal

SRC = 'C:/Polyana/Export/Terrain/'
DST = '/Game/Polyana/Terrain/Masks'
MAPS = ['T_GF_Flora', 'T_GF_Flora2', 'T_GF_Flora3', 'T_GF_Masks']   # 09.12в: и маска грунта (тот же модификатор GF_TexturePatch_Channels)
COVER = 'PCG_GF_Cover'
CAMP_BOX = (-600.0, -450.0, 200.0, 650.0)   # палатка, штандарт, тропа, костёр (см)


def _actor(label):
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == label:
            return a


def textures():
    tasks = []
    for n in MAPS:
        t = unreal.AssetImportTask()
        t.filename = SRC + n + '.png'; t.destination_path = DST; t.destination_name = n
        t.automated = True; t.replace_existing = True; t.save = False
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    out = []
    for n in MAPS:
        tex = unreal.load_asset(DST + '/' + n)
        tex.set_editor_property('srgb', False)
        tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP)
        tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        unreal.EditorAssetLibrary.save_loaded_asset(tex, False)
        out.append((n, tex.blueprint_get_size_x()))
    reread()
    return out


def reread():
    """Модификатор каналов перечитывает текстуры и сохраняется. Вызывать ещё раз отдельно после textures()."""
    mod = _actor('GF_TexturePatch_Channels')
    mod.modify()
    c = mod.get_component_by_class(unreal.TexturePatchModifier)
    c.modify()
    c.update_from_texture()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    return 'reread'


def _grid():
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_class().get_name() == 'PCGWorldActor':
            return float(a.bp_get_pcg_grid_size())
    return 25600.0


def cells(box=None):
    """Ячейки покрова: [(метка актора ячейки, локальный PCG-компонент)], только задевающие box (xmin, ymin, xmax, ymax), см."""
    g = _grid()
    graph = _actor(COVER).get_component_by_class(unreal.PCGComponent).get_graph()
    out = []
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_class().get_name() != 'PCGPartitionActor':
            continue
        p = a.get_actor_location()          # центр ячейки
        if box is not None:
            x0, y0, x1, y1 = box
            if p.x + g / 2 <= x0 or p.x - g / 2 >= x1 or p.y + g / 2 <= y0 or p.y - g / 2 >= y1:
                continue
        for lc in a.get_components_by_class(unreal.PCGComponent):
            if lc.get_graph() == graph:
                out.append((a.get_actor_label(), lc))
    return out


def count(box=None):
    n = 0
    for label, lc in cells(box):
        for c in lc.get_owner().get_components_by_class(unreal.InstancedStaticMeshComponent):
            n += c.get_instance_count()
    return n


def pcg(box=None):
    if box is None:
        # с разбиением на ячейки cleanup_local(True) + generate_local(True) в одном вызове не работает: очистка удаляет
        # локальные компоненты ячеек, и генерация тихо не запускается (09.12). Принудительная генерация сама заменяет старое.
        c = _actor(COVER).get_component_by_class(unreal.PCGComponent)
        c.generate_local(True)
        return 'started: whole cover'
    cs = cells(box)
    for label, lc in cs:
        lc.generate_local(True)
    return 'started: %d cells %s' % (len(cs), [l for l, _ in cs])
