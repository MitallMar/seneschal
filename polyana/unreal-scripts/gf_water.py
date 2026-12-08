# Полянка «Великий лес» — вода болота штатной водной системой Unreal (08.12.2026).
# Water Zone + Water Body Lake: замкнутый сплайн на высоте плана (WATER_Z = −1,25 м) вдоль берега,
# чуть заходит на сушу — где земля выше воды, её закрывает сама земля. Рельеф уже вырезан генератором,
# поэтому озеро землю не трогает (affects_landscape = False, без LakeModifier).
# Материал — дочерний от /Water/.../Water_Material_Lake: тёмная «чайная» вода, без пены и волн.
# ВАЖНО: в SceneCapture2D (gf_capture) вода не видна — проверять рендером MRQ.
# Запуск: import gf_water as Wt; Wt.build()
import math
import unreal

Z = -125.0
MI = '/Game/Polyana/Materials/MI_GF_SwampWater'


def shore_y(x):                       # тот же берег, что в great_forest_plan.py, м
    return 14.2 + 1.6 * math.sin(x / 6.3 + 0.7) + 0.9 * math.sin(x / 2.7 + 2.1)


def material():
    mel = unreal.MaterialEditingLibrary; lib = unreal.EditorAssetLibrary
    base = unreal.load_asset('/Water/Materials/WaterSurface/Water_Material_Lake')
    mi = unreal.load_asset(MI) if lib.does_asset_exist(MI) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        MI.rsplit('/', 1)[1], MI.rsplit('/', 1)[0], unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property('parent', base)
    # единицы как у родителя (по умолчанию Absorption 10/150/350, a=8)
    mel.set_material_instance_vector_parameter_value(mi, 'Absorption', unreal.LinearColor(60, 170, 420, 8))
    mel.set_material_instance_vector_parameter_value(mi, 'Scattering', unreal.LinearColor(0.05, 0.03, 0.012, 0.5))
    mel.set_material_instance_vector_parameter_value(mi, 'Water Albedo', unreal.LinearColor(0.35, 0.3, 0.2, 0.5))
    mel.set_material_instance_scalar_parameter_value(mi, 'Foam Opacity', 0.0)
    mel.set_material_instance_scalar_parameter_value(mi, 'Default Near Normal Strength', 0.15)
    lib.save_loaded_asset(mi, False)
    return mi


def build():
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() in ('GF_SwampLake', 'GF_WaterZone', 'GF_SwampWater'):
            sub.destroy_actor(a)
    zone = sub.spawn_actor_from_class(unreal.WaterZone, unreal.Vector(0, 0, Z))
    zone.set_actor_label('GF_WaterZone'); zone.set_folder_path('Terrain')
    # 08.12: setka vody iz pliток 24 m (tile_size 2400); plitka, vyshedshaya za polovinu zone_extent, ne risuetsya -
    # pri 9000 voda obryvalas' na Y 24 m. 12000 (+-60 m) - plitki do 48 m vkhodyat
    zone.set_editor_property('zone_extent', unreal.Vector2D(12000, 12000))
    lake = sub.spawn_actor_from_class(unreal.WaterBodyLake, unreal.Vector(0, 0, Z))
    lake.set_actor_label('GF_SwampLake'); lake.set_folder_path('Terrain')
    sp = lake.get_water_spline()
    sp.clear_spline_points(False)
    for i in range(42):
        x = -41 + i * 2.0
        sp.add_spline_point(unreal.Vector(x * 100, (shore_y(x) - 1.5) * 100, 0), unreal.SplineCoordinateSpace.LOCAL, False)
    sp.add_spline_point(unreal.Vector(4100, 4100, 0), unreal.SplineCoordinateSpace.LOCAL, False)
    sp.add_spline_point(unreal.Vector(-4100, 4100, 0), unreal.SplineCoordinateSpace.LOCAL, False)
    sp.set_closed_loop(True, False)
    for i in range(sp.get_number_of_spline_points()):
        sp.set_spline_point_type(i, unreal.SplinePointType.LINEAR, False)
    sp.update_spline()
    lake.set_water_waves(None)                         # стоячая вода
    c = lake.get_component_by_class(unreal.WaterBodyLakeComponent)
    c.set_editor_property('affects_landscape', False)
    # 08.12: svoy material M_GF_SwampWater (gf_water_material.py) - u Water_Material_Lake na Mesh Terrain dno vidno naskvoz'
    import gf_water_material as WM
    c.set_editor_property('water_material', unreal.load_asset(WM.MAT))
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    print('GF_WATER lake', sp.get_number_of_spline_points(), 'points')
    return lake
