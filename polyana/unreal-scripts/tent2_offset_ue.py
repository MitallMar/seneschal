# Палатка со смещённой вершиной (09.12.2026) — обновление в Unreal (Полянка).
# Сетки — C:/Polyana/Export/Tent2_offset (tent2_offset.py, Blender в фоне). Запуск в Unreal (run_python), по шагам:
#   import sys, importlib; sys.path.append('C:/Polyana/Export/Tent2_offset'); import tent2_offset_ue as O; importlib.reload(O)
#   O.backup()            # копия .uasset папки Tent2 и лож — до правки
#   O.reimport()          # переимпорт на месте (replace_existing), лишние материалы импорта — удалить, слоты — свои MI
#   O.check()             # размеры, вершина, Nanite (у ткани и меток — выкл.)
#   O.cloth_meshes()      # узлы ткани: StaticMesh → пусто → путь
#   (MCP) AgentNativeTools.RunDataflowNodeFunction(<CA>.CA_Tent2:EmbeddedDataflow.PinTop|TabSel, 'Transfer')
#   O.counts()            # ждём PinTop 240, TabSel 1122
#   O.evaluate()          # пересчёт и сохранение ассета ткани (MRQ берёт с диска)
#   O.beds()              # ложа головой ко входу: поворот 180°, центр в +20 см от шеста к входу (локально палатки)
#   O.refresh_component() # ChaosClothComponent заново получает ассет
# Откат: O.reimport(src='C:/Polyana/Export/Tent2'), cloth_meshes, Transfer, evaluate, O.beds(old=True).
import unreal, json, os, shutil, math, datetime

EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
SRC = 'C:/Polyana/Export/Tent2_offset'
ROOT = '/Game/Polyana/Props/Tent2'
MAT = ROOT + '/Materials'
BED = '/Game/Polyana/Props/Bedroll'
CA = ROOT + '/CA_Tent2'
PROJ = 'C:/Polyana/Unreal/Polyana'
SLOT_MI = {'Tent2_Outer': MAT + '/MI_Tent2_Outer', 'Tent2_OuterPatch': MAT + '/MI_Tent2_OuterPatch', 'Tent2_Door': MAT + '/MI_Tent2_Door',
           'Tent2_Timber': MAT + '/MI_Tent2_Timber', 'Tent2_Hemp': MAT + '/MI_Tent2_Hemp',
           'Tent2_Sim': MAT + '/MI_Tent2_Outer', 'Tent2_Marker': MAT + '/MI_Tent2_Outer'}
MESHES = ['SM_Tent2_Sim', 'SM_Tent2_Sim_srgbfix', 'SM_Tent2_Render', 'SM_Tent2_Frame',
          'SM_Tent2_PinMarker', 'SM_Tent2_FreeMarker', 'SM_Tent2_DoorMarker', 'SM_Tent2_NoDoorMarker']
NANITE = {'SM_Tent2_Frame'}
NODE_MESH = {'Import': 'SM_Tent2_Sim', 'ImportRender': 'SM_Tent2_Render', 'ImportPins': 'SM_Tent2_PinMarker',
             'ImportFree': 'SM_Tent2_FreeMarker', 'ImportHem': 'SM_Tent2_DoorMarker', 'ImportNoHem': 'SM_Tent2_NoDoorMarker'}
# стоянка L_TerrainTest: центр палатки и поворот (вход — +Y локально палатки после FBX)
CENTER = unreal.Vector(-300.0, -150.0, 27.9)
YAW = -25.0
# ложа, локально палатки (см, Unreal, вход +Y). Было: (±44, −20), изголовье к задней стене.
# Стало: изголовье ко входу (поворот 180°), изголовье в 25 см от передней стенки (+140), ноги в глубину.
BEDS_NEW = [('Camp_SM_Bed_Made', -44.0, 20.0, 180.0), ('Camp_SM_Bed_TurnedDown', 44.0, 20.0, 180.0)]
BEDS_OLD = [('Camp_SM_Bed_Made', -44.0, -20.0, 0.0), ('Camp_SM_Bed_TurnedDown', 44.0, -20.0, 0.0)]


def _les():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def backup():
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M')
    dst = PROJ + '/Saved/Backup_Tent2_offset_' + stamp
    n = 0
    for sub in ('Content/Polyana/Props/Tent2', 'Content/Polyana/Props/Bedroll'):
        src = PROJ + '/' + sub
        for dp, _, fs in os.walk(src):
            for f in fs:
                if f.endswith('.uasset') or f.endswith('.ubulk') or f.endswith('.uexp'):
                    rel = os.path.relpath(os.path.join(dp, f), PROJ)
                    os.makedirs(os.path.dirname(os.path.join(dst, rel)), exist_ok=True)
                    shutil.copy2(os.path.join(dp, f), os.path.join(dst, rel)); n += 1
    return {'backup': dst, 'files': n}


def reimport(src=SRC):
    before = set(EAL.list_assets(ROOT, recursive=True))
    tasks = []
    for n in MESHES:
        t = unreal.AssetImportTask(); t.filename = src + '/%s.fbx' % n; t.destination_path = ROOT
        t.automated = True; t.replace_existing = True; t.save = False; tasks.append(t)
    AT.import_asset_tasks(tasks)
    imported = [p for t in tasks for p in t.imported_object_paths]
    removed = []
    for a in sorted(set(EAL.list_assets(ROOT, recursive=True)) - before):
        o = unreal.load_asset(a)
        if isinstance(o, (unreal.MaterialInterface, unreal.Texture)):
            EAL.delete_asset(a); removed.append(a)
    out = {}
    for n in MESHES:
        sm = unreal.load_asset(ROOT + '/' + n)
        if sm is None: out[n] = 'НЕТ'; continue
        slots = []
        for i, s in enumerate(sm.static_materials):
            key = str(s.material_slot_name).split('.')[0]
            if key in SLOT_MI: sm.set_material(i, unreal.load_asset(SLOT_MI[key]))
            slots.append(key)
        ns = sm.get_editor_property('nanite_settings')
        if ns.enabled != (n in NANITE):
            ns.enabled = (n in NANITE); sm.set_editor_property('nanite_settings', ns)
        EAL.save_loaded_asset(sm, False)
        out[n] = slots
    return {'imported': len(imported), 'removed_new_assets': removed, 'slots': out}


def check():
    out = {}
    for n in MESHES:
        sm = unreal.load_asset(ROOT + '/' + n)
        md = sm.get_static_mesh_description(0)
        b = sm.get_bounding_box()
        out[n] = {'verts': md.get_vertex_count(), 'min': [round(v, 1) for v in (b.min.x, b.min.y, b.min.z)],
                  'max': [round(v, 1) for v in (b.max.x, b.max.y, b.max.z)], 'nanite': sm.get_editor_property('nanite_settings').enabled}
    # вершина полотна: самая высокая точка физической сетки (ждём y ≈ +46,7 см — к входу)
    sm = unreal.load_asset(ROOT + '/SM_Tent2_Sim'); md = sm.get_static_mesh_description(0)
    best = None
    for i in range(md.get_vertex_count()):
        p = md.get_vertex_position(unreal.VertexID(i))
        if best is None or p.z > best.z: best = p
    out['apex'] = [round(best.x, 1), round(best.y, 1), round(best.z, 1)]
    return out


def _node(n): return unreal.load_object(None, CA + '.CA_Tent2:EmbeddedDataflow.' + n)
def _df(): return unreal.DataflowAgentToolset.get_default_object()
def _upd(n, d): return _df().call_method('UpdateNode', args=(_node(n), json.dumps(d)))
def node_info(n): return json.loads(str(_df().call_method('GetNodeInfo', args=(_node(n),))))


def cloth_meshes():
    r = {}
    for n in NODE_MESH: _upd(n, {'StaticMesh': None})
    for n, m in NODE_MESH.items(): r[n] = str(_upd(n, {'StaticMesh': ROOT + '/%s.%s' % (m, m)}))[:80]
    for n in ('PinTop', 'TabSel'):
        _upd(n, {'Indices': [], 'SelectionOverrideType': 'ReplaceAll', 'SimTransferType': 'Use3DSimMesh'})
    return r


def counts():
    r = {}
    for n in ('PinTop', 'TabSel'):
        idx = node_info(n)['properties']['Indices']
        r[n] = 0 if idx in ('()', '', None) else str(idx).count(',') + 1
    return r


def evaluate():
    a = unreal.load_asset(CA)
    df = unreal.load_object(None, CA + '.CA_Tent2:EmbeddedDataflow')
    unreal.DataflowBlueprintLibrary.evaluate_terminal_node_by_name(df, 'Terminal', a)
    EAL.save_loaded_asset(a, False)
    return 'ok'


def _world(lx, ly):
    c, s = math.cos(math.radians(YAW)), math.sin(math.radians(YAW))
    return unreal.Vector(CENTER.x + lx * c - ly * s, CENTER.y + lx * s + ly * c, CENTER.z)


def beds(old=False):
    acts = {a.get_actor_label(): a for a in _les().get_all_level_actors()}
    out = {}
    for label, lx, ly, dyaw in (BEDS_OLD if old else BEDS_NEW):
        a = acts.get(label)
        if a is None: out[label] = 'нет на уровне'; continue
        a.modify()
        p = _world(lx, ly)
        a.set_actor_location_and_rotation(p, unreal.Rotator(0, 0, YAW + dyaw), False, False)
        r = a.get_actor_rotation()
        out[label] = [round(p.x, 1), round(p.y, 1), round(p.z, 1), round(r.yaw, 1)]
    return out


def refresh_component():
    acts = {a.get_actor_label(): a for a in _les().get_all_level_actors()}
    cl = acts.get('Camp_Tent2_Cloth')
    if cl is None: return 'нет Camp_Tent2_Cloth'
    comp = cl.get_components_by_class(unreal.ChaosClothComponent)[0]
    cl.modify()
    comp.set_editor_property('asset', None)
    comp.set_editor_property('asset', unreal.load_asset(CA))
    return str(comp.get_editor_property('asset').get_path_name())


def ground_under_beds():
    """Лучи под углами и серединой лож (уровень площадки 27,9)."""
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    ign = [a for a in _les().get_all_level_actors() if a.get_actor_label().startswith('Camp_')]
    out = {}
    for label, lx, ly, _ in BEDS_NEW:
        zs = []
        for dx in (-34, 0, 34):
            for dy in (-95, 0, 95):
                p = _world(lx + dx, ly + dy)
                hs = unreal.SystemLibrary.line_trace_multi(w, unreal.Vector(p.x, p.y, 400), unreal.Vector(p.x, p.y, -300),
                                                           unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ign, unreal.DrawDebugTrace.NONE, True)
                zs.append(round(hs[0].to_tuple()[4].z, 1) if hs else None)
        out[label] = zs
    return out
