# gf_flora_refresh.py — обновить покров «Великого леса» после пересчёта карт растений (09.12.2026).
# Карты считает great_forest_flora.py (фоновый Blender) → C:/Polyana/Export/Terrain/T_GF_Flora*.png.
# textures() — переимпорт карт растений и маски грунта в /Game/Polyana/Terrain/Masks (sRGB выкл., VectorDisplacementmap, без мипов),
#              модификатор GF_TexturePatch_Channels перечитывает текстуры, сохранить.
# pcg()      — перегенерировать PCG_GF_Cover (тяжело: редактор 2–3 мин почти не отвечает — не повторять вызов).
# Между ними — Build Mesh Partitions (AgentNativeTools.ExecuteMenuEntry, меню LevelEditor.MainMenu.Build).
import unreal

SRC = 'C:/Polyana/Export/Terrain/'
DST = '/Game/Polyana/Terrain/Masks'
MAPS = ['T_GF_Flora', 'T_GF_Flora2', 'T_GF_Flora3', 'T_GF_Masks']   # 09.12в: и маска грунта (тот же модификатор GF_TexturePatch_Channels)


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
    mod = _actor('GF_TexturePatch_Channels')
    mod.modify()
    c = mod.get_component_by_class(unreal.TexturePatchModifier)
    c.modify()
    c.update_from_texture()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    return out


def pcg():
    a = _actor('PCG_GF_Cover')
    c = a.get_component_by_class(unreal.PCGComponent)
    c.cleanup_local(True)
    c.generate_local(True)
    return 'started'
