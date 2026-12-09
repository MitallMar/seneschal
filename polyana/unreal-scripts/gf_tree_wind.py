# gf_tree_wind.py — ветер для ближайших к камере деревьев (09.12.2026).
# Деревья леса (GF_T_, GF_U_, GF_Pine_, GF_FS_, GF_VF_) стоят как SkeletalMeshActor — Dynamic Wind их не двигает
# (ветер у Megaplants работает через InstancedSkinnedMeshComponent + transform provider, как у PCG-покрова).
# Здесь: деревья у пути камеры (лагерь, наш берег, дальний берег в кадре разворота) переносятся в один актор
# GF_WindTrees — по компоненту InstancedSkinnedMesh на каждую сетку, Wind_TransformProvider (как у PCG_GF_Cover).
# Исходные акторы не удаляются: уходят в слой DL_ForestStatic (выключен в рендере и скрыт в редакторе).
#
#   import gf_tree_wind as TW
#   TW.plan(n=150)   — кого переносим (печать: по видам, дальность)
#   TW.build(n=150)  — перенести
#   TW.undo()        — вернуть как было (удалить GF_WindTrees, вернуть акторы в DL_Forest)
import math
import unreal

PREFIXES = ('GF_T_', 'GF_U_', 'GF_Pine_', 'GF_FS_', 'GF_VF_')
ACTOR = 'GF_WindTrees'
TP = '/ProceduralVegetationEditor/SampleAssets/Materials/GlobalFoliageActor/Wind_TransformProvider'
DL_FOREST = '/Game/Polyana/DataLayers/DL_Forest'
DL_STATIC = '/Game/Polyana/DataLayers/DL_ForestStatic'
NEAR = 2500.0          # до пути камеры (по горизонтали), см
TURN_R, TURN_DEV = 6500.0, 42.0   # кадр разворота: от точки взгляда, по сектору ±42° от оси 65°


def _cam_xy():
    import gf_flight as FL
    g, _, _ = FL._terrain_ground()
    fr, info = FL.trajectory(g, FL._pot())
    pts = [(f['x'], f['y']) for f in fr[::10]]
    try:
        import gf_wind_test as WT
        pts.append(WT.CAM_XY)
    except Exception:
        pass
    return pts, info['V']


def _trees():
    return [a for a in unreal.EditorLevelLibrary.get_all_level_actors()
            if a.get_actor_label().startswith(PREFIXES) and a.get_class().get_name() == 'SkeletalMeshActor']


def _pick(n):
    pts, V = _cam_xy()
    out = []
    for a in _trees():
        p = a.get_actor_location()
        d = min(math.hypot(p.x - x, p.y - y) for x, y in pts)
        score = d
        dx, dy = p.x - V[0], p.y - V[1]
        r = math.hypot(dx, dy)
        dev = abs((math.degrees(math.atan2(dy, dx)) - 65.0 + 180) % 360 - 180)
        if r < TURN_R and dev < TURN_DEV:
            score = min(score, r * 0.45)       # в кадре разворота — в приоритете, даже если далеко
        if score < max(NEAR, TURN_R * 0.45):
            out.append((score, a))
    out.sort(key=lambda t: t[0])
    return [a for _, a in out[:n]]


def plan(n=150):
    sel = _pick(n)
    kinds = {}
    for a in sel:
        m = a.skeletal_mesh_component.get_editor_property('skinned_asset').get_name()
        kinds[m] = kinds.get(m, 0) + 1
    print('wind trees: %d of %d' % (len(sel), len(_trees())), kinds)
    return sel


def _layer(path, create=False):
    dls = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem)
    asset = unreal.load_asset(path)
    if asset is None and create:
        asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(path.split('/')[-1], path.rsplit('/', 1)[0],
                                                                         unreal.DataLayerAsset, unreal.DataLayerFactory())
        asset.set_editor_property('data_layer_type', unreal.DataLayerType.RUNTIME)
        unreal.EditorAssetLibrary.save_loaded_asset(asset, False)
    for d in dls.get_all_data_layers():
        if d.get_asset() == asset:
            return dls, d
    if asset is not None and create:
        p = unreal.DataLayerCreationParameters()
        p.set_editor_property('data_layer_asset', asset)
        d = dls.create_data_layer_instance(p)
        return dls, d
    return dls, None


def build(n=150):
    undo()
    sel = _pick(n)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    tp = unreal.load_asset(TP)
    host = eas.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0))
    host.set_actor_label(ACTOR); host.set_folder_path('Forest/WindTrees')
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    # корень: сцена-компонент, чтобы было к чему крепить
    handles = sds.k2_gather_subobject_data_for_instance(host)
    root = handles[0]
    groups = {}
    for a in sel:
        mesh = a.skeletal_mesh_component.get_editor_property('skinned_asset')
        groups.setdefault(mesh.get_path_name(), (mesh, []))[1].append(a.get_actor_transform())
    made = 0
    for path, (mesh, tfs) in groups.items():
        h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root,
                                                                     new_class=unreal.InstancedSkinnedMeshComponent))
        comp = lib.get_object(lib.get_data(h))
        comp.set_skinned_asset_and_update(mesh)
        comp.set_transform_provider(tp)
        comp.set_editor_property('cast_shadow', True)
        comp.add_instances(tfs, [0] * len(tfs), False, True)
        made += len(tfs)
    # слои: новые — в DL_Forest, старые — в DL_ForestStatic (выключен)
    dls, dlf = _layer(DL_FOREST)
    if dlf:
        dls.add_actors_to_data_layer([host], dlf)
    dls, dst = _layer(DL_STATIC, create=True)
    if dst:
        dls.add_actors_to_data_layer(sel, dst)
        if dlf:
            dls.remove_actors_from_data_layer(sel, dlf)
        dst.set_editor_property('initial_runtime_state', unreal.DataLayerRuntimeState.UNLOADED)
        dls.set_data_layer_visibility(dst, False)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    print('GF_WindTrees: %d instances in %d components; static layer %s' % (made, len(groups), bool(dst)))
    return made


def undo():
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == ACTOR:
            eas.destroy_actor(a)
    dls, dst = _layer(DL_STATIC)
    if dst:
        moved = [a for a in _trees() if dst in (dls.get_actor_data_layers(a) if hasattr(dls, 'get_actor_data_layers') else [])]
        if not moved:
            moved = [a for a in _trees()]
        dls.remove_actors_from_data_layer(moved, dst)
        dls2, dlf = _layer(DL_FOREST)
        if dlf:
            dls.add_actors_to_data_layer(moved, dlf)
    return 'undone'
