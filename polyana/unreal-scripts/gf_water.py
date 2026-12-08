# Полянка «Великий лес» — вода болота: тёмная стоячая гладь на уровне плана (WATER_Z = −1.25 м), 08.12.2026.
# Простая плоскость с непрозрачным тёмным зеркальным материалом — болотная вода почти не прозрачна.
# Земля выше уровня воды плоскость закрывает сама. Запуск: import gf_water as Wt; Wt.build()
import unreal

MAT = '/Game/Polyana/Materials/M_GF_SwampWater'
Z = -125.0
LABEL = 'GF_SwampWater'


def material():
    lib = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary
    if lib.does_asset_exist(MAT):
        return unreal.load_asset(MAT)
    pkg, name = MAT.rsplit('/', 1)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, pkg, unreal.Material, unreal.MaterialFactoryNew())
    def vec(name, v, x, y):
        n = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, x, y)
        n.set_editor_property('parameter_name', name); n.set_editor_property('default_value', unreal.LinearColor(*v, 1))
        return n
    def sc(name, v, x, y):
        n = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y)
        n.set_editor_property('parameter_name', name); n.set_editor_property('default_value', v)
        return n
    mel.connect_material_property(vec('Color', (0.012, 0.016, 0.010), -300, 0), '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(sc('Roughness', 0.05, -300, 150), '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(sc('Specular', 0.5, -300, 250), '', unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    lib.save_loaded_asset(m, False)
    return m


def build():
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == LABEL:
            sub.destroy_actor(a)
    plane = unreal.load_asset('/Engine/BasicShapes/Plane')
    a = sub.spawn_actor_from_object(plane, unreal.Vector(0, 2500, Z), unreal.Rotator(0, 0, 0))
    a.set_actor_scale3d(unreal.Vector(80, 30, 1))          # x −40…40 м, y 10…40 м
    a.set_actor_label(LABEL); a.set_folder_path('Terrain')
    smc = a.get_component_by_class(unreal.StaticMeshComponent)
    smc.set_material(0, material())
    smc.set_editor_property('mobility', unreal.ComponentMobility.STATIC)
    smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    print('GF_WATER', a.get_actor_location(), a.get_actor_scale3d())
    return a
