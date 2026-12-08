# Полянка — вид огня костра (08.12.2026): цвет пламени по температуре (рампа «чёрное тело» в материале объёма),
# прозрачность по температуре, тлеющие угли и поленья (материал M_Embers).
# Запуск: import fire_look as FL; FL.ramps(); FL.embers_material(); FL.coals(); FL.print_fluid_calls()
# Итог 08.12 (FireTest18): пламя сплошными языками с переходом красный→оранжевый→жёлтый, угли тлеют, искры летят.
# Что дало главный эффект (по порядку): рампа цвета по температуре; Temperature Range 0..2.5 (шаблон красил всё выше 1
# одним цветом — «эмаль»); медленнее остывание; крупнее радиус источника при меньшем числе частиц; размытие движения
# (temporal 4); слабее свечение поленьев (экспозиция +3 умножает эмиссию в 8 раз — мелкий шум давал «искрящийся конус»).
import unreal

FX = '/Game/Polyana/FX'
GAS_MI = FX + '/MI_Campfire_Gas'
EMBERS = FX + '/M_Embers'
SRC = 'C:/Polyana/Export/Campfire'
lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def _import_tex(png, name, srgb=True):
    t = unreal.AssetImportTask()
    t.filename = f'{SRC}/{png}'; t.destination_path = FX; t.destination_name = name
    t.replace_existing = True; t.automated = True; t.save = True
    tools.import_asset_tasks([t])
    tex = unreal.load_asset(f'{FX}/{name}')
    tex.set_editor_property('srgb', srgb)
    tex.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP)
    tex.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
    tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)  # без сжатия
    lib.save_loaded_asset(tex, False)
    return tex


def ramps(fire_gain=1.5, opacity_gain=1.0):
    """Цвет огня — рампа по температуре (тёмно-красный → оранжевый → жёлтый → бледный), а не одна краска.
    Шаблон по умолчанию красит всю горячую область одним цветом Fire Color — отсюда «эмалированные точки»."""
    col = _import_tex('T_Fire_Blackbody.png', 'T_Fire_Blackbody', True)
    op = _import_tex('T_Fire_TempOpacity.png', 'T_Fire_TempOpacity', False)
    mi = unreal.load_asset(GAS_MI)
    mel.set_material_instance_static_switch_parameter_value(mi, 'Use Blackbody Curve', True)
    mel.set_material_instance_static_switch_parameter_value(mi, 'Use Temperature Opacity Curve', True)
    mel.set_material_instance_texture_parameter_value(mi, 'TemperatureRamp', col)
    mel.set_material_instance_texture_parameter_value(mi, 'TemperatureOpacityRamp', op)
    mel.set_material_instance_vector_parameter_value(mi, 'Fire Color', unreal.LinearColor(1, 1, 1, 0))
    mel.set_material_instance_scalar_parameter_value(mi, 'FireGain', fire_gain)
    mel.set_material_instance_scalar_parameter_value(mi, 'FireOpacityGain', opacity_gain)
    mel.update_material_instance(mi)
    lib.save_loaded_asset(mi, False)
    print('ramps ok')


def embers_material():
    """M_Embers: тёмная корка + светящиеся трещины по шуму в мировых координатах, медленное «дыхание» жара.
    Параметры: Glow (яркость), Threshold (доля светящегося), NoiseScale, HeightFade (см над низом объекта — выше не светит; большое число = светит везде)."""
    if lib.does_asset_exist(EMBERS):
        lib.delete_asset(EMBERS)
    m = tools.create_asset('M_Embers', FX, unreal.Material, unreal.MaterialFactoryNew())
    E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    def scalar(n, v, x, y):
        e = E(unreal.MaterialExpressionScalarParameter, x, y); e.set_editor_property('parameter_name', n); e.set_editor_property('default_value', v); return e
    def vec(n, c, x, y):
        e = E(unreal.MaterialExpressionVectorParameter, x, y); e.set_editor_property('parameter_name', n); e.set_editor_property('default_value', c); return e
    def op(cls, a, b, x, y, ia='A', ib='B'):
        e = E(cls, x, y); mel.connect_material_expressions(a, '', e, ia)
        if b is not None: mel.connect_material_expressions(b, '', e, ib)
        return e
    wp = E(unreal.MaterialExpressionWorldPosition, -1400, 0)
    ns = scalar('NoiseScale', 0.35, -1400, 120)
    # шум трещин
    n1 = E(unreal.MaterialExpressionNoise, -1000, 0)
    n1.set_editor_property('scale', 1.0); n1.set_editor_property('levels', 4); n1.set_editor_property('output_min', 0.0)
    n1.set_editor_property('output_max', 1.0); n1.set_editor_property('turbulence', True)
    p1 = op(unreal.MaterialExpressionMultiply, wp, ns, -1200, 40)
    mel.connect_material_expressions(p1, '', n1, 'Position')
    # дыхание: тот же шум крупнее, сдвиг по времени
    t = E(unreal.MaterialExpressionTime, -1400, 300)
    ts = E(unreal.MaterialExpressionMultiply, -1250, 300); ts.set_editor_property('const_b', 3.0); mel.connect_material_expressions(t, '', ts, 'A')
    tv = E(unreal.MaterialExpressionAppendVector, -1100, 300)
    zero2 = E(unreal.MaterialExpressionConstant2Vector, -1250, 380)
    mel.connect_material_expressions(zero2, '', tv, 'A'); mel.connect_material_expressions(ts, '', tv, 'B')
    p2a = E(unreal.MaterialExpressionMultiply, -1200, 200); p2a.set_editor_property('const_b', 0.08); mel.connect_material_expressions(wp, '', p2a, 'A')
    p2 = op(unreal.MaterialExpressionAdd, p2a, tv, -1000, 220)
    n2 = E(unreal.MaterialExpressionNoise, -850, 220)
    n2.set_editor_property('scale', 1.0); n2.set_editor_property('levels', 2); n2.set_editor_property('output_min', 0.55); n2.set_editor_property('output_max', 1.25)
    mel.connect_material_expressions(p2, '', n2, 'Position')
    # маска: порог
    thr = scalar('Threshold', 0.45, -1000, 120)
    sub = op(unreal.MaterialExpressionSubtract, n1, thr, -800, 40)
    sh = E(unreal.MaterialExpressionMultiply, -650, 40); sh.set_editor_property('const_b', 4.0); mel.connect_material_expressions(sub, '', sh, 'A')
    sat = E(unreal.MaterialExpressionSaturate, -500, 40); mel.connect_material_expressions(sh, '', sat, '')
    # затухание по высоте над низом объекта
    obj = E(unreal.MaterialExpressionObjectPositionWS, -1400, 500)
    dz = E(unreal.MaterialExpressionSubtract, -1200, 480)
    wz = E(unreal.MaterialExpressionComponentMask, -1300, 450); wz.set_editor_property('r', False); wz.set_editor_property('g', False); wz.set_editor_property('b', True)
    oz = E(unreal.MaterialExpressionComponentMask, -1300, 520); oz.set_editor_property('r', False); oz.set_editor_property('g', False); oz.set_editor_property('b', True)
    mel.connect_material_expressions(wp, '', wz, ''); mel.connect_material_expressions(obj, '', oz, '')
    mel.connect_material_expressions(wz, '', dz, 'A'); mel.connect_material_expressions(oz, '', dz, 'B')
    hf = scalar('HeightFade', 1000.0, -1200, 600)
    hmax = E(unreal.MaterialExpressionMax, -1050, 600); hmax.set_editor_property('const_b', 0.001); mel.connect_material_expressions(hf, '', hmax, 'A')
    hdiv = op(unreal.MaterialExpressionDivide, dz, hmax, -950, 500)
    h1 = E(unreal.MaterialExpressionOneMinus, -820, 500); mel.connect_material_expressions(hdiv, '', h1, '')
    hs = E(unreal.MaterialExpressionSaturate, -700, 500); mel.connect_material_expressions(h1, '', hs, '')
    mask = op(unreal.MaterialExpressionMultiply, sat, hs, -380, 100)
    mask2 = op(unreal.MaterialExpressionMultiply, mask, n2, -260, 140)
    col = vec('EmberColor', unreal.LinearColor(1.0, 0.28, 0.04, 1), -380, 260)
    glow = scalar('Glow', 20.0, -380, 340)
    em = op(unreal.MaterialExpressionMultiply, mask2, col, -120, 180)
    em2 = op(unreal.MaterialExpressionMultiply, em, glow, 20, 200)
    mel.connect_material_property(em2, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    base = vec('Crust', unreal.LinearColor(0.018, 0.016, 0.015, 1), -120, -120)
    tex = E(unreal.MaterialExpressionTextureSampleParameter2D, -400, -200); tex.set_editor_property('parameter_name', 'BaseTex')
    tex.set_editor_property('texture', unreal.load_asset('/Engine/EngineResources/WhiteSquareTexture'))
    bm = op(unreal.MaterialExpressionMultiply, tex, base, 60, -150)
    mel.connect_material_property(bm, '', unreal.MaterialProperty.MP_BASE_COLOR)
    r = E(unreal.MaterialExpressionConstant, 60, -40); r.set_editor_property('r', 0.92)
    mel.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m); lib.save_loaded_asset(m, False)
    # Яркость эмиссии считать с учётом экспозиции камеры (+3 = ×8): Glow 0.5 у углей уже ярко-оранжевый.
    for name, vals in [('MI_Coals', dict(Glow=0.5, Threshold=0.4, NoiseScale=0.35, HeightFade=1000.0)),
                       ('MI_CharredLogs', dict(Glow=0.04, Threshold=0.6, NoiseScale=0.06, HeightFade=12.0))]:
        p = f'{FX}/{name}'
        mi = unreal.load_asset(p) if lib.does_asset_exist(p) else tools.create_asset(name, FX, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mi.set_editor_property('parent', m)
        for k, v in vals.items():
            mel.set_material_instance_scalar_parameter_value(mi, k, v)
        if name == 'MI_CharredLogs':
            bark = unreal.load_asset('/Game/Megaplant_Library/Tree_Dead_Pine/Materials/MI_Dead_Pine_Bark_01')
            mel.set_material_instance_vector_parameter_value(mi, 'Crust', unreal.LinearColor(0.12, 0.1, 0.09, 1))
            try:
                bt = mel.get_material_instance_texture_parameter_value(bark, mel.get_texture_parameter_names(bark)[0])
                mel.set_material_instance_texture_parameter_value(mi, 'BaseTex', bt)
            except Exception as e:
                print('bark tex', e)
        lib.save_loaded_asset(mi, False)
    print('embers ok')


def coals():
    t = unreal.AssetImportTask(); t.filename = f'{SRC}/SM_Coals.obj'; t.destination_path = '/Game/Polyana/Props/Campfire'
    t.destination_name = 'SM_Coals'; t.replace_existing = True; t.automated = True; t.save = True
    tools.import_asset_tasks([t])
    sm = unreal.load_asset('/Game/Polyana/Props/Campfire/SM_Coals')
    sm.set_material(0, unreal.load_asset(f'{FX}/MI_Coals')); lib.save_loaded_asset(sm, False)
    logs = unreal.load_asset('/Game/Polyana/Props/Campfire/SM_FireLogs')
    logs.set_material(0, unreal.load_asset(f'{FX}/MI_CharredLogs')); lib.save_loaded_asset(logs, False)
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == 'Fire_Coals':
            sub.destroy_actor(a)
    a = sub.spawn_actor_from_object(sm, unreal.Vector(0, 0, 2), unreal.Rotator(0, 0, 0))
    a.set_actor_label('Fire_Coals'); a.set_folder_path('Campfire')
    print('coals ok', sm.get_bounding_box())


FLUID = '/Game/Polyana/FX/NS_Campfire_Fluid'
SPARKS = '/Game/Polyana/FX/NS_Campfire_Sparks'
# Сводка главного эмиттера Grid3D_Gas_Master_Emitter — через C++ AgentNativeTools.SetNiagaraParameter (NiagaraToolset её не видит).
MASTER = 'Constants.Grid3D_Gas_Master_Emitter.'
MASTER_PARAMS = [
    ('Grid3D_Gas_MaterialControls.Temperature Range', '0,2.5'),              # было 0,1: всё горячее — один цвет
    ('Grid3D_Advect_FluidAttribute.Dissipation Rate Temperature', '0.5'),   # было 1: языки длиннее, без «бусин»
    ('Grid3D_Advect_FluidAttribute.Subtraction Amount Temperature', '0.25'),  # было 0.5
    ('Grid3D_VorticityConfinementForce.VorticityMult', '1.5'),              # было 2.5: меньше «кудряшек»
    ('Grid3D_Gas_SplatParticleDataIntoRasterGrid.Temperature Scale', '20'),  # шаблонное, 7 — огонь гаснет
]
# Источник (ParticleSourceEmitter) — NiagaraToolset_System.SetStackInputData.
SOURCE_INPUTS = [
    ('EmitterUpdateScript', 'SpawnRate', ['SpawnRate'], 7000),                          # было 50000
    ('ParticleUpdateScript', 'SetFluidSourceAttributes', ['Temperature', 'B'], 0.28),   # было 1
    ('ParticleUpdateScript', 'SetFluidSourceAttributes', ['Radius', 'B'], 1.0),         # было 0.5: сплошной слой у поленьев
]
# Искры NS_Campfire_Sparks: эмиттер Fountain «Sparks» + CurlNoiseForce (сила 250, частота 40), 16/с, 0.8–2 с,
# размер 0.4–1 см, цвет (3, 0.75, 0.08), скорость 140 в конусе 20°, «гравитация» +40 (тёплый воздух), сопротивление 1.2.


def print_fluid_calls():
    import json
    for n, v in MASTER_PARAMS:
        print('AgentToolsNative.AgentNativeTools.SetNiagaraParameter',
              json.dumps({'SystemPath': FLUID, 'ParameterName': MASTER + n, 'Value': v}, ensure_ascii=False))
    for scr, mod, stack, v in SOURCE_INPUTS:
        print('NiagaraToolsets.NiagaraToolset_System.SetStackInputData', json.dumps({
            'stackInputRef': {'system': {'refPath': FLUID + '.NS_Campfire_Fluid'}, 'emitterName': 'ParticleSourceEmitter',
                              'scriptName': scr, 'moduleName': mod, 'inputNameStack': stack},
            'inputData': {'struct': {'refPath': '/Script/Niagara.NiagaraFloat'}, 'value': {'value': v}}}, ensure_ascii=False))
