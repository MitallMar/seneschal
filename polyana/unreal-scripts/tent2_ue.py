# Палатка Великого леса и два ложа (комплекты GPT Astra, 09.12.2026) в Unreal — Полянка.
# НЕ ПРОВЕРЕН в Unreal: написан, пока компьютер был выключен. Запускать по шагам, читать вывод каждого.
#   import importlib, tent2_ue as P; importlib.reload(P)
#   P.textures(); P.materials(); P.meshes(); P.check_meshes()
#   P.cloth(); P.pins(); P.evaluate()           # ткань: копия рабочего графа CA_Tent
#   P.place()                                    # на стоянку L_TerrainTest вместо шатра барона
# Исходники: C:/Polyana/Export/Tent2 (наши FBX + Maps художника), C:/Polyana/Export/Beds (комплект ложа как есть).
# Уроки шатра, учтённые здесь: закрепления не номерами (перенос по положению с меток), метка свободных мест обязательна,
# переимпорт — удалить и импортировать заново, Transfer — кнопкой через AgentNativeTools, растяжки 1.0/1.0,
# сохранять ассет ткани перед рендером, пробы — в L_TentTest, World Partition: actor.modify() перед правкой.
import unreal, json, math
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
SRC = 'C:/Polyana/Export/Tent2'
SRC_BED = 'C:/Polyana/Export/Beds'
ROOT = '/Game/Polyana/Props/Tent2'
BED = '/Game/Polyana/Props/Bedroll'
TEX, MAT = ROOT + '/Textures', ROOT + '/Materials'
BTEX = BED + '/Textures'
CA_SRC = '/Game/Polyana/Props/Tent/CA_Tent'
CA = ROOT + '/CA_Tent2'


# ---------------- текстуры
def _import(files, dest):
    tasks = []
    for f in files:
        t = unreal.AssetImportTask(); t.filename = f; t.destination_path = dest
        t.automated = True; t.replace_existing = True; t.save = False; tasks.append(t)
    AT.import_asset_tasks(tasks)
    return [p for t in tasks for p in t.imported_object_paths]


def _tex_settings(folder):
    out = []
    for a in EAL.list_assets(folder, recursive=False):
        t = unreal.load_asset(a)
        if not isinstance(t, unreal.Texture2D): continue
        n = t.get_name()
        if '_N_DX' in n:   # DirectX-нормаль: Normalmap, sRGB выкл., зелёный не переворачивать
            t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
            t.set_editor_property('srgb', False); t.set_editor_property('flip_green_channel', False)
        elif n.endswith('_ORM'):
            t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
            t.set_editor_property('srgb', False)
        else:
            t.set_editor_property('srgb', True)
        EAL.save_loaded_asset(t, False); out.append(n)
    return out


def textures():
    tent = ['Outer', 'OuterPatch', 'Door', 'Timber', 'Hemp']
    files = [SRC + '/Maps/%s_%s' % (p, s) for p in tent for s in ('BC.tga', 'N_DX.png', 'ORM.png')]
    files += [SRC + '/Maps/Outer_Detail_N_DX.png', SRC + '/Maps/Door_Detail_N_DX.png']
    _import(files, TEX)
    bf = [SRC_BED + '/Maps/%s_%s' % (p, s) for p in ('Tick', 'Blanket') for s in ('BC.tga', 'N_DX.png', 'ORM.png', 'Detail_N_DX.png')]
    _import(bf, BTEX)
    return _tex_settings(TEX) + _tex_settings(BTEX)


# ---------------- материалы: один мастер, UV текстуры — 0 или 1, деталь — отдельный тайлинг по U и V
def _master(path, uv_index, two_sided):
    name, folder = path.rsplit('/', 1)[1], path.rsplit('/', 1)[0]
    if EAL.does_asset_exist(path): EAL.delete_asset(path)
    m = AT.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('two_sided', two_sided)
    E = lambda cls, x, y: MEL.create_material_expression(m, cls, x, y)
    def tex(pn, x, y, st, default, uvs):
        e = E(unreal.MaterialExpressionTextureSampleParameter2D, x, y)
        e.set_editor_property('parameter_name', pn); e.set_editor_property('sampler_type', st)
        e.set_editor_property('texture', unreal.load_asset(default)); MEL.connect_material_expressions(uvs, '', e, 'UVs'); return e
    def scal(pn, v, x, y):
        e = E(unreal.MaterialExpressionScalarParameter, x, y); e.set_editor_property('parameter_name', pn); e.set_editor_property('default_value', v); return e
    tc = E(unreal.MaterialExpressionTextureCoordinate, -1500, 0); tc.set_editor_property('coordinate_index', uv_index)
    tc0 = E(unreal.MaterialExpressionTextureCoordinate, -1700, 400); tc0.set_editor_property('coordinate_index', 0)
    ap = E(unreal.MaterialExpressionAppendVector, -1500, 480)
    MEL.connect_material_expressions(scal('DetailTilingU', 8.0, -1700, 480), '', ap, 'A')
    MEL.connect_material_expressions(scal('DetailTilingV', 8.0, -1700, 560), '', ap, 'B')
    mul = E(unreal.MaterialExpressionMultiply, -1300, 420)
    MEL.connect_material_expressions(tc0, '', mul, 'A'); MEL.connect_material_expressions(ap, '', mul, 'B')
    C, N, K = unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
    first = TEX + '/Outer' if 'Tent2' in path else BTEX + '/Blanket'
    bc = tex('BaseTex', -900, -300, C, first + '_BC', tc)
    nm = tex('NormalTex', -900, 100, N, first + '_N_DX', tc)
    orm = tex('ORMTex', -900, 650, K, first + '_ORM', tc)
    det = tex('DetailNormalTex', -900, 380, N, first + '_Detail_N_DX' if 'Tent2' not in path else TEX + '/Outer_Detail_N_DX', mul)
    flat = E(unreal.MaterialExpressionConstant3Vector, -700, 460); flat.set_editor_property('constant', unreal.LinearColor(0, 0, 1, 1))
    lerp = E(unreal.MaterialExpressionLinearInterpolate, -500, 400)
    MEL.connect_material_expressions(flat, '', lerp, 'A'); MEL.connect_material_expressions(det, 'RGB', lerp, 'B')
    MEL.connect_material_expressions(scal('DetailStrength', 0.45, -700, 540), '', lerp, 'Alpha')
    bl = E(unreal.MaterialExpressionMaterialFunctionCall, -300, 200)
    bl.set_material_function(unreal.load_asset('/Engine/Functions/Engine_MaterialFunctions02/Utility/BlendAngleCorrectedNormals'))
    MEL.connect_material_expressions(nm, 'RGB', bl, 'BaseNormal'); MEL.connect_material_expressions(lerp, '', bl, 'AdditionalNormal')
    MEL.connect_material_property(bl, '', unreal.MaterialProperty.MP_NORMAL)
    tint = E(unreal.MaterialExpressionVectorParameter, -700, -420); tint.set_editor_property('parameter_name', 'Tint'); tint.set_editor_property('default_value', unreal.LinearColor(1, 1, 1, 1))
    cm = E(unreal.MaterialExpressionMultiply, -400, -330)
    MEL.connect_material_expressions(bc, 'RGB', cm, 'A'); MEL.connect_material_expressions(tint, '', cm, 'B')
    MEL.connect_material_property(cm, '', unreal.MaterialProperty.MP_BASE_COLOR)
    rm = E(unreal.MaterialExpressionMultiply, -400, 700)
    MEL.connect_material_expressions(orm, 'G', rm, 'A'); MEL.connect_material_expressions(scal('RoughnessScale', 1.0, -700, 780), '', rm, 'B')
    MEL.connect_material_property(rm, '', unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(orm, 'R', unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    MEL.recompile_material(m); EAL.save_loaded_asset(m, False)
    return m


def _mi(path, parent, tex_base, detail, scal):
    name, folder = path.rsplit('/', 1)[1], path.rsplit('/', 1)[0]
    if EAL.does_asset_exist(path): EAL.delete_asset(path)
    i = AT.create_asset(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(i, parent)
    for p, s in (('BaseTex', '_BC'), ('NormalTex', '_N_DX'), ('ORMTex', '_ORM')):
        MEL.set_material_instance_texture_parameter_value(i, p, unreal.load_asset(tex_base + s))
    if detail: MEL.set_material_instance_texture_parameter_value(i, 'DetailNormalTex', unreal.load_asset(detail))
    for k, v in scal.items(): MEL.set_material_instance_scalar_parameter_value(i, k, v)
    EAL.save_loaded_asset(i, False); return path


# Деталь нити на палатке берёт UV0 = UV выкроек (1 = 12 м): 1200 см / 8,5 см ≈ 141 повтор — тот же метрический шаг нити,
# что у парусины шатра (тайл 8,5 см), одинаковый на всех панелях. Художник советует начать с 8 повторов на текстурные UV
# (~30 см) — сверить на крупном плане и подобрать.
TENT_DETAIL = {'DetailTilingU': 141.0, 'DetailTilingV': 141.0, 'DetailStrength': 0.45}


def materials():
    mt = _master(MAT + '/M_Tent2_Cloth', 1, True)    # ткань: текстуры по UV1, Two Sided
    mp = _master(MAT + '/M_Tent2_Prop', 0, False)    # каркас: обычный, по UV0, без детали
    mb = _master(BED + '/M_Bedroll', 0, False)        # ложа: по UV0
    r = [_mi(MAT + '/MI_Tent2_Outer', mt, TEX + '/Outer', TEX + '/Outer_Detail_N_DX', TENT_DETAIL),
         _mi(MAT + '/MI_Tent2_OuterPatch', mt, TEX + '/OuterPatch', TEX + '/Outer_Detail_N_DX', TENT_DETAIL),
         _mi(MAT + '/MI_Tent2_Door', mt, TEX + '/Door', TEX + '/Door_Detail_N_DX', TENT_DETAIL),
         _mi(MAT + '/MI_Tent2_Timber', mp, TEX + '/Timber', None, {'DetailStrength': 0.0}),
         _mi(MAT + '/MI_Tent2_Hemp', mp, TEX + '/Hemp', None, {'DetailStrength': 0.0}),
         # одеяло: по совету художника 6 повторов по ширине и 14 по длине (сверить, какая ось UV — длина)
         _mi(BED + '/MI_Bed_Blanket', mb, BTEX + '/Blanket', BTEX + '/Blanket_Detail_N_DX', {'DetailTilingU': 6.0, 'DetailTilingV': 14.0, 'DetailStrength': 0.45}),
         _mi(BED + '/MI_Bed_Tick', mb, BTEX + '/Tick', BTEX + '/Tick_Detail_N_DX', {'DetailTilingU': 6.0, 'DetailTilingV': 14.0, 'DetailStrength': 0.3})]
    out = []
    for m in (mt, mp, mb):   # текст ошибок компиляции — только так (урок навыка)
        out.append((m.get_name(), str(unreal.MaterialEditingLibrary.get_statistics(m).num_pixel_shader_instructions)))
    return r, out


# ---------------- сетки (все FBX; переимпорт — только удалить и импортировать заново)
SLOT_MI = {'Tent2_Outer': MAT + '/MI_Tent2_Outer', 'Tent2_OuterPatch': MAT + '/MI_Tent2_OuterPatch', 'Tent2_Door': MAT + '/MI_Tent2_Door',
           'Tent2_Timber': MAT + '/MI_Tent2_Timber', 'Tent2_Hemp': MAT + '/MI_Tent2_Hemp',
           'Tent2_Sim': MAT + '/MI_Tent2_Outer', 'Tent2_Marker': MAT + '/MI_Tent2_Outer',
           'Tick': BED + '/MI_Bed_Tick', 'Blanket': BED + '/MI_Bed_Blanket'}
MESHES = ['SM_Tent2_Sim', 'SM_Tent2_Sim_srgbfix', 'SM_Tent2_Render', 'SM_Tent2_Frame',
          'SM_Tent2_PinMarker', 'SM_Tent2_FreeMarker', 'SM_Tent2_DoorMarker', 'SM_Tent2_NoDoorMarker']
NANITE = {'SM_Tent2_Frame', 'SM_Bed_Made', 'SM_Bed_TurnedDown'}


def _import_mesh(fbx, dest, name):
    p = dest + '/' + name
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    before = set(EAL.list_assets(dest, recursive=False))
    _import([fbx], dest)
    # Interchange мог создать свои материалы/текстуры из FBX — убрать, назначаем свои
    for a in set(EAL.list_assets(dest, recursive=False)) - before:
        o = unreal.load_asset(a)
        if isinstance(o, (unreal.MaterialInterface, unreal.Texture)) : EAL.delete_asset(a)
    sm = unreal.load_asset(p)
    if sm is None: return (name, 'НЕ ИМПОРТИРОВАН — смотреть журнал (LogsToolset)')
    for i, s in enumerate(sm.static_materials):
        key = str(s.material_slot_name).split('.')[0]
        if key in SLOT_MI: sm.set_material(i, unreal.load_asset(SLOT_MI[key]))
    if name in NANITE:
        ns = sm.get_editor_property('nanite_settings'); ns.enabled = True; sm.set_editor_property('nanite_settings', ns)
    EAL.save_loaded_asset(sm, False)
    return name


def meshes():
    r = [_import_mesh(SRC + '/%s.fbx' % n, ROOT, n) for n in MESHES]
    r += [_import_mesh(SRC_BED + '/Meshes/%s.fbx' % n, BED, n) for n in ('SM_Bed_Made', 'SM_Bed_TurnedDown')]
    return r


def check_meshes():
    """Размеры в см и знак оси входа. Ждём: Sim/Render 247.6 × 289 × 168 (низ −3), ложа ~74 × 195."""
    out = {}
    for n in MESHES + ['SM_Bed_Made', 'SM_Bed_TurnedDown']:
        p = (BED if 'Bed' in n else ROOT) + '/' + n
        sm = unreal.load_asset(p)
        if not sm: out[n] = None; continue
        b = sm.get_bounding_box()
        out[n] = {'min': [round(v, 1) for v in (b.min.x, b.min.y, b.min.z)], 'max': [round(v, 1) for v in (b.max.x, b.max.y, b.max.z)],
                  'verts': sm.get_num_vertices(0), 'tris': sm.get_num_triangles(0)}
    d = out.get('SM_Tent2_DoorMarker')
    if d: out['door_side_y'] = '+Y' if d['min'][1] + d['max'][1] > 0 else '-Y'   # в Blender вход −Y; FBX в Unreal может отразить Y
    return out


# ---------------- ткань: копия рабочего графа шатра
def _node(n): return unreal.load_object(None, CA + '.CA_Tent2:EmbeddedDataflow.' + n)
def _df_tool(): return unreal.DataflowAgentToolset.get_default_object()
def _upd(n, d): return _df_tool().call_method('UpdateNode', args=(_node(n), json.dumps(d)))
def node_info(n): return json.loads(str(_df_tool().call_method('GetNodeInfo', args=(_node(n),))))


# узлы графа CA_Tent → наши меши. Hem/NoHem у шатра = «лёгкие части»; у палатки ими становятся створки входа.
NODE_MESH = {'Import': 'SM_Tent2_Sim', 'ImportRender': 'SM_Tent2_Render', 'ImportPins': 'SM_Tent2_PinMarker',
             'ImportFree': 'SM_Tent2_FreeMarker', 'ImportHem': 'SM_Tent2_DoorMarker', 'ImportNoHem': 'SM_Tent2_NoDoorMarker'}


def cloth():
    if not EAL.does_asset_exist(CA):
        EAL.duplicate_asset(CA_SRC, CA)
    before = {n: node_info(n)['properties'] for n in ('MaxDistance', 'Mass', 'Bending', 'Tethers', 'Solver', 'Proxy')}
    json.dump(before, open('C:/Polyana/Unreal/Polyana/Saved/CA_Tent2_props_before.json', 'w'), ensure_ascii=False, indent=1)
    for n in NODE_MESH: _upd(n, {'StaticMesh': None})          # урок 9: пустой меш и снова путь
    for n, m in NODE_MESH.items(): _upd(n, {'StaticMesh': ROOT + '/%s.%s' % (m, m)})
    for n in ('PinTop', 'TabSel'):
        _upd(n, {'Indices': [], 'SelectionOverrideType': 'ReplaceAll', 'SimTransferType': 'Use3DSimMesh'})
    # Стартовые значения художника: лён 0,35 кг/м², створки 0,28 (карта TabDensity: Low — полотно, High — створки).
    # Пользователь считал ткань шатра лёгкой — смотреть первым делом, править шагами ~15 %.
    _upd('Mass', {'DensityWeighted': {'Low': 0.35, 'High': 0.28, 'WeightMap': 'TabDensity'}})
    return CA


def pins():
    """Перенос закреплений и створок по положению — кнопкой Transfer. Ждём PinTop = 240, TabSel = 1122."""
    nt = unreal.AgentNativeTools if hasattr(unreal, 'AgentNativeTools') else None
    res = {}
    for n in ('PinTop', 'TabSel'):
        path = CA + '.CA_Tent2:EmbeddedDataflow.' + n
        res[n] = path   # кнопку жать через MCP: AgentToolsNative.AgentNativeTools.RunDataflowNodeFunction(NodePath, 'Transfer')
    return res


def count(n):
    idx = node_info(n)['properties']['Indices']; return 0 if idx == '()' else idx.count(',') + 1


def max_distance_binary(high_cm=7.0):
    """Запасной путь, если подвижность из цвета вершин не пойдёт: закреплённые 0, остальное — high_cm (створки тоже)."""
    return _upd('MaxDistance', {'MaxDistance': {'Low': 0.0, 'High': high_cm, 'WeightMap': 'MaxDistance'}})


def evaluate():
    a = unreal.load_asset(CA)
    df = unreal.load_object(None, CA + '.CA_Tent2:EmbeddedDataflow')
    unreal.DataflowBlueprintLibrary.evaluate_terminal_node_by_name(df, 'Terminal', a)
    EAL.save_loaded_asset(a, False)     # MRQ берёт ткань с диска
    return 'ok'


# ---------------- стоянка (L_TerrainTest): палатка вместо шатра, ложа внутри
CAMP_CENTER = unreal.Vector(-300.0, -150.0, 27.9)   # центр стоянки и уровень площадки (как у шатра)
OLD_YAW = 65.0                                      # у шатра вход смотрел в +X локально → мир 65°
BEDS = [('SM_Bed_Made', -44.0, 20.0), ('SM_Bed_TurnedDown', 44.0, 20.0)]   # см, в осях Blender: изголовье к задней стене


def place(door_side=None):
    les = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    door_side = door_side or check_meshes()['door_side_y']
    flip = 1.0 if door_side == '-Y' else -1.0        # знак Y Blender → Unreal
    yaw = OLD_YAW + (90.0 if door_side == '-Y' else -90.0)   # повернуть вход туда же, куда смотрел шатёр
    # шатёр барона — не удалять: в отдельный слой данных «Шатёр», выгружен (MRQ не учитывает «скрыто»)
    old = [a for a in les.get_all_level_actors() if a.get_actor_label() in ('Camp_Tent_Frame', 'Camp_Tent_Floor', 'Camp_Tent_Cloth')]
    for a in old: a.modify()
    rot = unreal.Rotator(0, 0, yaw)  # roll, pitch, yaw
    made = []
    fr = les.spawn_actor_from_object(unreal.load_asset(ROOT + '/SM_Tent2_Frame'), CAMP_CENTER, rot); fr.set_actor_label('Camp_Tent2_Frame'); made.append(fr)
    cl = les.spawn_actor_from_class(unreal.Actor, CAMP_CENTER, rot); cl.set_actor_label('Camp_Tent2_Cloth')
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    root = sds.k2_gather_subobject_data_for_instance(cl)[0]
    h, _ = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.ChaosClothComponent))
    comp = cl.get_components_by_class(unreal.ChaosClothComponent)[0]
    comp.set_editor_property('asset', unreal.load_asset(CA)); made.append(cl)
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for n, x, y in BEDS:
        y *= flip
        p = unreal.Vector(CAMP_CENTER.x + x * c - y * s, CAMP_CENTER.y + x * s + y * c, CAMP_CENTER.z)
        b = les.spawn_actor_from_object(unreal.load_asset(BED + '/' + n), p, rot); b.set_actor_label('Camp_' + n); made.append(b)
    for a in made: a.set_folder_path('Camp')
    return {'yaw': yaw, 'flip': flip, 'old_shater': [a.get_actor_label() for a in old], 'new': [a.get_actor_label() for a in made],
            'next': 'слои данных: новые — в DL_Camp, старые — в новый DL_Shater (Unloaded); проверить низ лучами; save_dirty_packages(True, True)'}
