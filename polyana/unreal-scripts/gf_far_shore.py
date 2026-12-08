# gf_far_shore.py - kamernoe boloto: berega i les vokrug, 08.12.2026.
# Zachem: boloto tyanulos' do kraya uchastka (Y 41 m, X +-41 m), dal'she pusto - voda otrazhala nebo,
# kak ozero do gorizonta. Teper' boloto ~44 x 18 m (dal'niy bereg Y ~30 m, boka X ~+-22 m), so vsekh storon les.
# - Zemlya vnutri uchastka podnyata modifikatorom GF_BogBanks (TexturePatchModifier, vysota ADDITIVE,
#   tekstura T_GF_BogBanks iz great-forest/gf_bog_banks.py) - kopiya GF_CampSmooth s drugim patchem.
# - Za kraem uchastka (|X|, Y > 40 m) zemli net: nizkaya podlozhka iz kubov /Engine/BasicShapes/Cube
#   (verkh PLATFORM_Z, kak u kraya podnyatoy zemli), na ney tyomnaya stena eli.
# - Derev'ya - gf_bank_trees.json (gf_bog_banks.py) cherez gf_props_place.py, prefiks GF_FS_.
# Vsyo v papke Forest/FarShore i v sloe dannykh DL_Forest. build(), clear().
import unreal
import gf_props_place

PREFIX = 'GF_FS_'
TREES = 'C:/Polyana/Export/Terrain/gf_bank_trees.json'
CUBE = '/Engine/BasicShapes/Cube'
GROUND_MAT = '/Game/Polyana/Terrain/M_GreatForest_Ground'
WATER_Z = -125.0
PLATFORM_Z = WATER_Z + 60.0    # = PLATFORM_Z v gf_bog_banks.py
PLOT = 4000.0                  # kray uchastka, sm
FAR_Y, SIDE_X = 3000.0, 2200.0  # novye berega (dlya chistki predmetov bolota)
SIDE_Y0 = 1400.0


def clear():
    return gf_props_place.clear(PREFIX)


def trim_bog(margin=350.0):
    """ubrat' predmety bolota (gf_bog_props.json, GF_B_), okazavshiesya na novom beregu;
    sukhostoy (snag) ostavit' - stoit u kromki i v lesu"""
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    n = 0
    for a in eas.get_all_level_actors():
        l = a.get_actor_label()
        if not l.startswith('GF_B_') or l.startswith('GF_B_snag'):
            continue
        p = a.get_actor_location()
        if p.y > FAR_Y - margin or (p.y > SIDE_Y0 and abs(p.x) > SIDE_X - margin):
            eas.destroy_actor(a); n += 1
    return n


def _platforms(eas, made):
    cube = unreal.load_asset(CUBE)
    mat = unreal.load_asset(GROUND_MAT) if unreal.EditorAssetLibrary.does_asset_exist(GROUND_MAT) else None
    h, far = 400.0, 2200.0
    # (imya, tsentr X, tsentr Y, razmer X, razmer Y), sm; chut' zakhodyat pod kray uchastka (-30 sm)
    boxes = [('N', 0.0, PLOT - 30 + far / 2, 2 * (PLOT + far), far),
             ('E', PLOT - 30 + far / 2, (400 + PLOT) / 2, far, PLOT - 400),
             ('W', -(PLOT - 30 + far / 2), (400 + PLOT) / 2, far, PLOT - 400)]
    for name, x, y, sx, sy in boxes:
        a = eas.spawn_actor_from_object(cube, unreal.Vector(x, y, PLATFORM_Z - h / 2), unreal.Rotator(0, 0, 0))
        a.set_actor_scale3d(unreal.Vector(sx / 100.0, sy / 100.0, h / 100.0))
        if mat:
            a.static_mesh_component.set_material(0, mat)
        a.set_actor_label('%sPlatform_%s' % (PREFIX, name))
        a.set_folder_path('Forest/FarShore/Platform')
        made.append(a)


def build():
    clear()
    trim_bog()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    made = []
    _platforms(eas, made)
    made += gf_props_place.place(TREES, PREFIX, 'Forest/FarShore')
    # v sloy lesa - chtoby vyklyuchat' vmeste s nim
    dls = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem)
    dla = unreal.load_asset('/Game/Polyana/DataLayers/DL_Forest')
    for d in dls.get_all_data_layers():
        if d.get_asset() == dla:
            dls.add_actors_to_data_layer(made, d)
    return len(made)
