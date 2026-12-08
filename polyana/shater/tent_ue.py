# Шатёр барона в Unreal (Полянка): текстуры художника, материал, импорт сеток, ткань, расстановка.
# Запуск: import tent_ue as T; T.textures(); T.material(); T.meshes(); T.cloth(); T.place(...)
import unreal, os, json, math
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
ROOT = '/Game/Polyana/Props/Tent'
TEX = ROOT + '/Textures'; MAT = ROOT + '/Materials'
SRC_TEX = 'C:/Polyana/Export/Camp/Tent'
SRC_OBJ = 'C:/Polyana/Export/Tent'

def _import_tex(files, dest):
    tasks = []
    for f in files:
        t = unreal.AssetImportTask(); t.filename = f; t.destination_path = dest
        t.automated = True; t.replace_existing = True; t.save = False; tasks.append(t)
    AT.import_asset_tasks(tasks)

def textures():
    out = []
    for part in ('Canvas', 'Roof', 'Valance'):
        d = SRC_TEX + '/' + part
        _import_tex([d + '/%s_%s' % (part, s) for s in ('BC.tga', 'N_DX.png', 'ORM.png')], TEX)
    _import_tex([SRC_TEX + '/Linen_Detail_N_DX.png'], TEX)
    for a in EAL.list_assets(TEX, recursive=False):
        t = unreal.load_asset(a)
        if not isinstance(t, unreal.Texture2D): continue
        n = t.get_name()
        if '_N_DX' in n:
            t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
            t.set_editor_property('srgb', False); t.set_editor_property('flip_green_channel', False)
        elif n.endswith('_ORM'):
            t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
            t.set_editor_property('srgb', False)
        else:
            t.set_editor_property('srgb', True)
        t.set_editor_property('address_x', unreal.TextureAddress.TA_WRAP)
        t.set_editor_property('address_y', unreal.TextureAddress.TA_WRAP)
        EAL.save_loaded_asset(t, False); out.append(n)
    return out

def _p(m, cls, x, y):
    return MEL.create_material_expression(m, cls, x, y)

def material(name='M_Tent_Cloth'):
    """Мастер ткани шатра: Masked, Two Sided, клип 0.4; BC/N/ORM + деталь льна в мировом масштабе UV."""
    path = MAT + '/' + name
    if EAL.does_asset_exist(path): EAL.delete_asset(path)
    m = AT.create_asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property('two_sided', True)
    m.set_editor_property('opacity_mask_clip_value', 0.4)
    def tex(pname, x, y, st, default):
        e = _p(m, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
        e.set_editor_property('parameter_name', pname); e.set_editor_property('sampler_type', st)
        e.set_editor_property('texture', unreal.load_asset(default)); return e
    def scal(pname, v, x, y):
        e = _p(m, unreal.MaterialExpressionScalarParameter, x, y)
        e.set_editor_property('parameter_name', pname); e.set_editor_property('default_value', v); return e
    bc = tex('BaseTex', -900, -300, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, TEX + '/Canvas_BC')
    nm = tex('NormalTex', -900, 100, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, TEX + '/Canvas_N_DX')
    orm = tex('ORMTex', -900, 500, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, TEX + '/Canvas_ORM')
    # деталь льна: UV × DetailTiling
    tc = _p(m, unreal.MaterialExpressionTextureCoordinate, -1500, 300)
    dt = scal('DetailTiling', 17.0, -1500, 400)
    mul = _p(m, unreal.MaterialExpressionMultiply, -1300, 300)
    MEL.connect_material_expressions(tc, '', mul, 'A'); MEL.connect_material_expressions(dt, '', mul, 'B')
    det = tex('DetailNormalTex', -900, 300, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, TEX + '/Linen_Detail_N_DX')
    MEL.connect_material_expressions(mul, '', det, 'UVs')
    flat = _p(m, unreal.MaterialExpressionConstant3Vector, -700, 380); flat.set_editor_property('constant', unreal.LinearColor(0, 0, 1, 1))
    ds = scal('DetailStrength', 0.3, -700, 460)
    lerp = _p(m, unreal.MaterialExpressionLinearInterpolate, -500, 330)
    MEL.connect_material_expressions(flat, '', lerp, 'A'); MEL.connect_material_expressions(det, 'RGB', lerp, 'B'); MEL.connect_material_expressions(ds, '', lerp, 'Alpha')
    blend = _p(m, unreal.MaterialExpressionMaterialFunctionCall, -300, 150)
    blend.set_material_function(unreal.load_asset('/Engine/Functions/Engine_MaterialFunctions02/Utility/BlendAngleCorrectedNormals'))
    MEL.connect_material_expressions(nm, 'RGB', blend, 'BaseNormal'); MEL.connect_material_expressions(lerp, '', blend, 'AdditionalNormal')
    MEL.connect_material_property(blend, '', unreal.MaterialProperty.MP_NORMAL)
    # цвет, оттенок
    tint = _p(m, unreal.MaterialExpressionVectorParameter, -700, -420); tint.set_editor_property('parameter_name', 'Tint'); tint.set_editor_property('default_value', unreal.LinearColor(1, 1, 1, 1))
    cm = _p(m, unreal.MaterialExpressionMultiply, -400, -330)
    MEL.connect_material_expressions(bc, 'RGB', cm, 'A'); MEL.connect_material_expressions(tint, '', cm, 'B')
    MEL.connect_material_property(cm, '', unreal.MaterialProperty.MP_BASE_COLOR)
    # маска
    om = scal('OpacityMin', 1.0, -700, -150)
    mx = _p(m, unreal.MaterialExpressionMax, -400, -180)
    MEL.connect_material_expressions(bc, 'A', mx, 'A'); MEL.connect_material_expressions(om, '', mx, 'B')
    MEL.connect_material_property(mx, '', unreal.MaterialProperty.MP_OPACITY_MASK)
    # ORM
    rs = scal('RoughnessScale', 1.0, -700, 620)
    rm = _p(m, unreal.MaterialExpressionMultiply, -400, 560)
    MEL.connect_material_expressions(orm, 'G', rm, 'A'); MEL.connect_material_expressions(rs, '', rm, 'B')
    MEL.connect_material_property(rm, '', unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(orm, 'R', unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    MEL.recompile_material(m); EAL.save_loaded_asset(m, False)
    # экземпляры
    res = []
    for mi, part, om_v in (('MI_Tent_Roof', 'Roof', 1.0), ('MI_Tent_Wall', 'Canvas', 1.0), ('MI_Tent_Valance', 'Valance', 0.0)):
        p = MAT + '/' + mi
        if EAL.does_asset_exist(p): EAL.delete_asset(p)
        inst = AT.create_asset(mi, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(inst, m)
        MEL.set_material_instance_texture_parameter_value(inst, 'BaseTex', unreal.load_asset(TEX + '/%s_BC' % part))
        MEL.set_material_instance_texture_parameter_value(inst, 'NormalTex', unreal.load_asset(TEX + '/%s_N_DX' % part))
        MEL.set_material_instance_texture_parameter_value(inst, 'ORMTex', unreal.load_asset(TEX + '/%s_ORM' % part))
        MEL.set_material_instance_scalar_parameter_value(inst, 'OpacityMin', om_v)
        EAL.save_loaded_asset(inst, False); res.append(p)
    return res

def meshes():
    import polyana_import as PI
    PI.MAT_MAP.update({'Tent_Roof': MAT + '/MI_Tent_Roof', 'Tent_Wall': MAT + '/MI_Tent_Wall',
                       'Tent_Valance': MAT + '/MI_Tent_Valance',
                       'Tent_Wood': '/Game/Polyana/Props/Standard/Materials/MI_Std_Wood',
                       'Tent_Stake': '/Game/Polyana/Props/Standard/Materials/MI_Std_DarkWood'})
    for n in ('SM_Tent_ClothSim', 'SM_Tent_ClothRender', 'SM_Tent_Frame'):
        if EAL.does_asset_exist(ROOT + '/' + n): EAL.delete_asset(ROOT + '/' + n)
    r = PI.import_objs([(SRC_OBJ + '/SM_Tent_Frame.obj', ROOT, 'SM_Tent_Frame')], nanite=True)
    r += PI.import_objs([(SRC_OBJ + '/SM_Tent_ClothSim.obj', ROOT, 'SM_Tent_ClothSim'),
                         (SRC_OBJ + '/SM_Tent_ClothRender.obj', ROOT, 'SM_Tent_ClothRender')], nanite=False)
    for n in ('SM_Tent_ClothSim', 'SM_Tent_ClothRender'):
        sm = unreal.load_asset(ROOT + '/' + n)
        r.append((n, sm.get_num_vertices(0), sm.get_num_triangles(0)))
    return r

# ---------------- ткань
CA = ROOT + '/CA_Tent'
def _df():
    return unreal.load_object(None, CA + '.CA_Tent:EmbeddedDataflow')
def cloth(src='/Game/Polyana/Props/Standard/CA_Std_Banner'):
    """Копия графа ткани штандарта, сетки и закрепления шатра. Возвращает пути узлов для правки инструментами Dataflow."""
    if not EAL.does_asset_exist(CA):
        EAL.duplicate_asset(src, CA)
    return CA
def evaluate():
    a = unreal.load_asset(CA)
    unreal.DataflowBlueprintLibrary.evaluate_terminal_node_by_name(_df(), 'Terminal', a)
    EAL.save_loaded_asset(a, False)
    return 'ok'
def cfg():
    return json.load(open(SRC_OBJ + '/tent_cloth_cfg.json'))

# ---------------- тестовая камера: неподвижный общий план шатра
def test_seq(cam_xyz, target_xyz, frames=300, dst='/Game/Polyana/Cinematics/LS_Tent_Test',
             src='/Game/Polyana/Cinematics/LS_Luzhok_Flight'):
    if not EAL.does_asset_exist(dst): EAL.duplicate_asset(src, dst)
    seq = unreal.load_asset(dst)
    seq.set_playback_start(0); seq.set_playback_end(frames)
    for t in seq.get_tracks():
        for s in t.get_sections(): s.set_range(0, frames)
    tr = None
    for b in seq.get_bindings():
        for t in b.get_tracks():
            if isinstance(t, unreal.MovieScene3DTransformTrack): tr = t
    sec = tr.get_sections()[0]; sec.set_range(0, frames)
    ch = sec.get_all_channels()
    for c in ch[:6]:
        for k in list(c.get_keys()): c.remove_key(k)
    x, y, z = cam_xyz; tx, ty, tz = target_xyz
    yaw = math.degrees(math.atan2(ty - y, tx - x)); pitch = math.degrees(math.atan2(tz - z, math.hypot(tx - x, ty - y)))
    for c, v in zip(ch[:6], (x, y, z, 0.0, pitch, yaw)):
        c.add_key(unreal.FrameNumber(0), v, interpolation=unreal.MovieSceneKeyInterpolation.CONSTANT)
    EAL.save_asset(dst, only_if_is_dirty=False)
    return dst, round(pitch, 1), round(yaw, 1)

# ---------------- пол: циновка и ковры
SRC_FLOOR = 'C:/Polyana/Export/Tent/Floor'
def floor():
    names = ('Floor_Mat', 'Rug_A', 'Rug_B')
    files = []
    for n in names: files += [SRC_FLOOR + '/%s_%s' % (n, s) for s in ('BC.tga', 'N_DX.png', 'ORM.png')]
    _import_tex(files, TEX)
    for n in names:
        for s in ('BC', 'N_DX', 'ORM'):
            t = unreal.load_asset(TEX + '/%s_%s' % (n, s))
            if s == 'N_DX':
                t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP); t.set_editor_property('srgb', False)
            elif s == 'ORM':
                t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS); t.set_editor_property('srgb', False)
            EAL.save_loaded_asset(t, False)
    m = unreal.load_asset(MAT + '/M_Tent_Cloth'); res = []
    for mi, n, om, dts in (('MI_Tent_FloorMat', 'Floor_Mat', 1.0, 0.0), ('MI_Tent_RugA', 'Rug_A', 0.0, 0.0), ('MI_Tent_RugB', 'Rug_B', 0.0, 0.0)):
        p = MAT + '/' + mi
        if EAL.does_asset_exist(p): EAL.delete_asset(p)
        inst = AT.create_asset(mi, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(inst, m)
        MEL.set_material_instance_texture_parameter_value(inst, 'BaseTex', unreal.load_asset(TEX + '/%s_BC' % n))
        MEL.set_material_instance_texture_parameter_value(inst, 'NormalTex', unreal.load_asset(TEX + '/%s_N_DX' % n))
        MEL.set_material_instance_texture_parameter_value(inst, 'ORMTex', unreal.load_asset(TEX + '/%s_ORM' % n))
        MEL.set_material_instance_scalar_parameter_value(inst, 'OpacityMin', om)
        MEL.set_material_instance_scalar_parameter_value(inst, 'DetailStrength', dts)
        EAL.save_loaded_asset(inst, False); res.append(p)
    import polyana_import as PI
    PI.MAT_MAP.update({'Tent_FloorMat': MAT + '/MI_Tent_FloorMat', 'Tent_RugA': MAT + '/MI_Tent_RugA', 'Tent_RugB': MAT + '/MI_Tent_RugB'})
    if EAL.does_asset_exist(ROOT + '/SM_Tent_Floor'): EAL.delete_asset(ROOT + '/SM_Tent_Floor')
    res += PI.import_objs([(SRC_FLOOR + '/SM_Tent_Floor.obj', ROOT, 'SM_Tent_Floor')], nanite=False)
    return res

# ---------------- 08.12, ~10:30: полный переимпорт, перенос закреплений, настройки парусины
def _node(n): return unreal.load_object(None, CA + '.CA_Tent:EmbeddedDataflow.' + n)
def _upd(n, d):
    return unreal.DataflowAgentToolset.get_default_object().call_method('UpdateNode', args=(_node(n), json.dumps(d)))
MESHES = [('SM_Tent_ClothSim', False), ('SM_Tent_ClothRender', False), ('SM_Tent_Frame', True),
          ('SM_Tent_PinMarker', False), ('SM_Tent_FreeMarker', False), ('SM_Tent_HemMarker', False), ('SM_Tent_NoHemMarker', False)]
NODE_MESH = {'Import': 'SM_Tent_ClothSim', 'ImportRender': 'SM_Tent_ClothRender', 'ImportPins': 'SM_Tent_PinMarker',
             'ImportFree': 'SM_Tent_FreeMarker', 'ImportHem': 'SM_Tent_HemMarker', 'ImportNoHem': 'SM_Tent_NoHemMarker'}
def reimport_all():
    """Удалить и импортировать заново все меши шатра (Interchange иначе может не обновить), заново выставить в узлах."""
    import polyana_import as PI
    PI.MAT_MAP.update({'Tent_Roof': MAT + '/MI_Tent_Roof', 'Tent_Wall': MAT + '/MI_Tent_Wall', 'Tent_Valance': MAT + '/MI_Tent_Valance',
                       'Tent_Wood': '/Game/Polyana/Props/Standard/Materials/MI_Std_Wood', 'Tent_Stake': '/Game/Polyana/Props/Standard/Materials/MI_Std_DarkWood',
                       'Tent_Marker': MAT + '/MI_Tent_Wall', 'Tent_FloorMat': MAT + '/MI_Tent_FloorMat', 'Tent_RugA': MAT + '/MI_Tent_RugA', 'Tent_RugB': MAT + '/MI_Tent_RugB'})
    for n in NODE_MESH: _upd(n, {'StaticMesh': None})
    out = []
    for n, nan in MESHES:
        if EAL.does_asset_exist(ROOT + '/' + n): EAL.delete_asset(ROOT + '/' + n)
        out += PI.import_objs([(SRC_OBJ + '/' + n + '.obj', ROOT, n)], nanite=nan)
    if EAL.does_asset_exist(ROOT + '/SM_Tent_Floor'): EAL.delete_asset(ROOT + '/SM_Tent_Floor')
    out += PI.import_objs([(SRC_FLOOR + '/SM_Tent_Floor.obj', ROOT, 'SM_Tent_Floor')], nanite=False)
    for node, n in NODE_MESH.items(): _upd(node, {'StaticMesh': ROOT + '/' + n + '.' + n})
    for n in ('PinTop', 'TabSel'): _upd(n, {'Indices': [], 'SelectionOverrideType': 'ReplaceAll', 'SimTransferType': 'Use3DSimMesh'})
    return out
def count(n):
    s = json.loads(str(unreal.DataflowAgentToolset.get_default_object().call_method('GetNodeInfo', args=(_node(n),))))
    idx = s['properties']['Indices']; return 0 if idx == '()' else idx.count(',') + 1
def canvas_settings(dens=0.9, dens_light=0.55, bend=0.6, bend_light=0.37, buck=0.45, buck_light=0.27, detail_tiling=10.0, detail_strength=0.45):
    """Парусина тяжелее и жёстче на изгиб; лёгкие части (TabSel → карта TabDensity) — как лён штандарта."""
    _upd('Mass', {'DensityWeighted': {'Low': dens, 'High': dens_light, 'WeightMap': 'TabDensity'}})
    _upd('Bending', {'BendingStiffness': {'bIsAnimatable': True, 'Low': bend, 'High': bend_light, 'WeightMap': 'TabDensity'},
                     'BucklingStiffness': {'bIsAnimatable': True, 'Low': buck, 'High': buck_light, 'WeightMap': 'TabDensity'}})
    for mi in ('MI_Tent_Roof', 'MI_Tent_Wall', 'MI_Tent_Valance'):
        inst = unreal.load_asset(MAT + '/' + mi)
        MEL.set_material_instance_scalar_parameter_value(inst, 'DetailTiling', detail_tiling)
        MEL.set_material_instance_scalar_parameter_value(inst, 'DetailStrength', detail_strength)
        EAL.save_loaded_asset(inst, False)
    return 'ok'
