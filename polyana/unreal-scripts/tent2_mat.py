# Ткань палатки и ложа «с износом» (09.12.2026): карты художника + сканы Megascans + грязь/пятна/выгорание в материале.
#   import importlib, tent2_mat as M; importlib.reload(M); M.build(); M.apply()
# Мастера: M_Tent2_Worn (карты художника по UV1, сканы по UV0 = выкройки, 1 = 12 м) и M_Bedroll_Worn (всё по UV0).
# Высота над землёй = WorldPosition.z − ObjectPosition.z (актор стоит на земле): грязь снизу, выгорание сверху.
import unreal
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
FAB = '/Game/Fab/Megascans/Surfaces/'
SCAN = {
    'cotton': FAB + 'Fabric_Clothes_Cotton_Plain_Weave_White_xfeced0qx/High/xfeced0qx_tier_1/Textures/T_xfeced0qx_4K_',
    'wool': FAB + 'Plain_Wool_Fabric_umonab2dy/High/umonab2dy_tier_1/Textures/T_umonab2dy_4K_',
    'canvas': FAB + 'Military_Trenches_Detail_Sandbag_Canvas_ydzoagbga/High/ydzoagbga_tier_1/Textures/T_ydzoagbga_4k_',
}
STAIN = FAB + 'Stained_Tarp_vdbldju/High/vdbldju_tier_1/Textures/T_vdbldju_4K_B'
SCAN_MEAN = {'cotton': 0.730, 'wool': 0.2115, 'canvas': 0.311}   # средняя линейная яркость скана (посчитано по картам)
STAIN_MEAN = 0.0507
TEX = '/Game/Polyana/Props/Tent2/Textures/'
BTEX = '/Game/Polyana/Props/Bedroll/Textures/'

ALBEDO = r'''
float3 W = float3(0.299, 0.587, 0.114);
float3 c = BC * Tint;
c *= lerp(1.0, dot(SB, W) / max(ScanMean, 0.001), ScanAlbedo);
float m = dot(MT, W) / StainMean;
c *= 1.0 + MacroStrength * (m - 1.0) * 4.0;
float s = dot(ST, W) / StainMean;
float stain = saturate((1.0 - s) * 5.0);
c *= 1.0 - StainStrength * stain;
float d = saturate(1.0 - H / max(DirtHeight, 1.0));
d = d * d * (0.55 + 0.45 * saturate(2.0 - s));
c = lerp(c, DirtColor, saturate(d * DirtStrength));
float b = saturate((H - BleachStart) / 60.0);
float g = dot(c, float3(0.333, 0.333, 0.334));
c = lerp(c, lerp(c, g.xxx, 0.45) * 1.12, b * BleachStrength);
return c;
'''
ROUGH = r'''
float3 W = float3(0.299, 0.587, 0.114);
float r = lerp(AR, SR, ScanRough);
float s = dot(ST, W) / StainMean;
float d = saturate(1.0 - H / max(DirtHeight, 1.0));
d = d * d * (0.55 + 0.45 * saturate(2.0 - s));
return saturate(lerp(r, DirtRough, saturate(d * DirtStrength)));
'''


def _custom(m, code, out_type, names, x, y):
    e = MEL.create_material_expression(m, unreal.MaterialExpressionCustom, x, y)
    e.set_editor_property('code', code)
    e.set_editor_property('output_type', out_type)
    ins = []
    for n in names:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); ins.append(ci)
    e.set_editor_property('inputs', ins)
    return e


def master(path, artist_uv, two_sided, scan):
    name, folder = path.rsplit('/', 1)[1], path.rsplit('/', 1)[0]
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    m = AT.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('two_sided', two_sided)
    E = lambda cls, x, y: MEL.create_material_expression(m, cls, x, y)
    C = MEL.connect_material_expressions

    def scal(pn, v, x, y):
        e = E(unreal.MaterialExpressionScalarParameter, x, y)
        e.set_editor_property('parameter_name', pn); e.set_editor_property('default_value', v); return e

    def vec(pn, v, x, y):
        e = E(unreal.MaterialExpressionVectorParameter, x, y)
        e.set_editor_property('parameter_name', pn); e.set_editor_property('default_value', unreal.LinearColor(*v)); return e

    def tex(pn, default, st, uvs, x, y):
        e = E(unreal.MaterialExpressionTextureSampleParameter2D, x, y)
        e.set_editor_property('parameter_name', pn); e.set_editor_property('sampler_type', st)
        e.set_editor_property('texture', unreal.load_asset(default))
        e.set_editor_property('sampler_source', unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        C(uvs, '', e, 'UVs'); return e

    Col, Nrm, Msk = (unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL,
                     unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    uva = E(unreal.MaterialExpressionTextureCoordinate, -2200, -200); uva.set_editor_property('coordinate_index', artist_uv)
    uv0 = E(unreal.MaterialExpressionTextureCoordinate, -2200, 400); uv0.set_editor_property('coordinate_index', 0)

    def tiled(pu, pv, du, dv, y):
        ap = E(unreal.MaterialExpressionAppendVector, -2000, y)
        C(scal(pu, du, -2200, y), '', ap, 'A'); C(scal(pv, dv, -2200, y + 70), '', ap, 'B')
        mu = E(unreal.MaterialExpressionMultiply, -1850, y)
        C(uv0, '', mu, 'A'); C(ap, '', mu, 'B'); return mu
    scan_uv = tiled('ScanTilingU', 'ScanTilingV', 24.0, 24.0, 520)
    stain_uv = tiled('StainTilingU', 'StainTilingV', 2.0, 2.0, 700)
    macro_uv = tiled('MacroTilingU', 'MacroTilingV', 0.6, 0.6, 880)

    first = TEX + 'Outer' if artist_uv == 1 else BTEX + 'Blanket'
    bc = tex('BaseTex', first + '_BC', Col, uva, -1500, -500)
    nm = tex('NormalTex', first + '_N_DX', Nrm, uva, -1500, -200)
    orm = tex('ORMTex', first + '_ORM', Msk, uva, -1500, 100)
    sb = tex('ScanBase', SCAN[scan] + 'B', Col, scan_uv, -1500, 400)
    sn = tex('ScanNormal', SCAN[scan] + 'N', Nrm, scan_uv, -1500, 700)
    so = tex('ScanORM', SCAN[scan] + 'ORM', Msk, scan_uv, -1500, 1000)
    st = tex('StainTex', STAIN, Col, stain_uv, -1500, 1300)
    mt = tex('MacroTex', STAIN, Col, macro_uv, -1500, 1600)

    wp = E(unreal.MaterialExpressionWorldPosition, -1500, 1900)
    op = E(unreal.MaterialExpressionActorPositionWS, -1500, 2000)   # не ObjectPositionWS: тот даёт центр габаритов, а не точку на земле
    sub = E(unreal.MaterialExpressionSubtract, -1300, 1950)
    C(wp, '', sub, 'A'); C(op, '', sub, 'B')
    hz = E(unreal.MaterialExpressionComponentMask, -1150, 1950)
    hz.set_editor_property('r', False); hz.set_editor_property('g', False); hz.set_editor_property('b', True); hz.set_editor_property('a', False)
    C(sub, '', hz, '')

    names = ['BC', 'SB', 'ST', 'MT', 'H', 'Tint', 'ScanAlbedo', 'ScanMean', 'StainMean', 'MacroStrength', 'StainStrength',
             'DirtHeight', 'DirtStrength', 'DirtColor', 'BleachStart', 'BleachStrength']
    alb = _custom(m, ALBEDO, unreal.CustomMaterialOutputType.CMOT_FLOAT3, names, -700, -300)
    C(bc, 'RGB', alb, 'BC'); C(sb, 'RGB', alb, 'SB'); C(st, 'RGB', alb, 'ST'); C(mt, 'RGB', alb, 'MT'); C(hz, '', alb, 'H')
    C(vec('Tint', (1, 1, 1, 1), -1000, -700), '', alb, 'Tint')
    C(scal('ScanAlbedo', 0.6, -1000, -600), '', alb, 'ScanAlbedo')
    C(scal('ScanMean', SCAN_MEAN[scan], -1000, -540), '', alb, 'ScanMean')
    C(scal('StainMean', STAIN_MEAN, -1000, -480), '', alb, 'StainMean')
    C(scal('MacroStrength', 0.04, -1000, -420), '', alb, 'MacroStrength')
    C(scal('StainStrength', 0.2, -1000, -360), '', alb, 'StainStrength')
    dh = scal('DirtHeight', 35.0, -1000, -300); ds = scal('DirtStrength', 0.75, -1000, -240)
    C(dh, '', alb, 'DirtHeight'); C(ds, '', alb, 'DirtStrength')
    C(vec('DirtColor', (0.055, 0.042, 0.03, 1), -1000, -180), '', alb, 'DirtColor')
    C(scal('BleachStart', 90.0, -1000, -120), '', alb, 'BleachStart')
    C(scal('BleachStrength', 0.15, -1000, -60), '', alb, 'BleachStrength')
    MEL.connect_material_property(alb, '', unreal.MaterialProperty.MP_BASE_COLOR)

    rg = _custom(m, ROUGH, unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                 ['AR', 'SR', 'ST', 'H', 'ScanRough', 'StainMean', 'DirtHeight', 'DirtStrength', 'DirtRough'], -700, 300)
    C(orm, 'G', rg, 'AR'); C(so, 'G', rg, 'SR'); C(st, 'RGB', rg, 'ST'); C(hz, '', rg, 'H')
    C(scal('ScanRough', 0.6, -1000, 300), '', rg, 'ScanRough')
    C(scal('StainMean', STAIN_MEAN, -1000, -480), '', rg, 'StainMean')
    C(dh, '', rg, 'DirtHeight'); C(ds, '', rg, 'DirtStrength')
    C(scal('DirtRough', 0.78, -1000, 360), '', rg, 'DirtRough')
    MEL.connect_material_property(rg, '', unreal.MaterialProperty.MP_ROUGHNESS)

    # нормаль: художник + скан (сила ScanNormalStrength)
    flat = E(unreal.MaterialExpressionConstant3Vector, -1000, 800); flat.set_editor_property('constant', unreal.LinearColor(0, 0, 1, 1))
    lp = E(unreal.MaterialExpressionLinearInterpolate, -800, 750)
    C(flat, '', lp, 'A'); C(sn, 'RGB', lp, 'B'); C(scal('ScanNormalStrength', 1.0, -1000, 900), '', lp, 'Alpha')
    bl = E(unreal.MaterialExpressionMaterialFunctionCall, -500, 600)
    bl.set_material_function(unreal.load_asset('/Engine/Functions/Engine_MaterialFunctions02/Utility/BlendAngleCorrectedNormals'))
    C(nm, 'RGB', bl, 'BaseNormal'); C(lp, '', bl, 'AdditionalNormal')
    MEL.connect_material_property(bl, '', unreal.MaterialProperty.MP_NORMAL)
    ao = E(unreal.MaterialExpressionMultiply, -800, 1100)
    C(orm, 'R', ao, 'A'); C(so, 'R', ao, 'B')
    MEL.connect_material_property(ao, '', unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    MEL.recompile_material(m); EAL.save_loaded_asset(m, False)
    return m


# экземпляры: (MI, мастер, карты художника, скан, параметры)
TENT_MI = '/Game/Polyana/Props/Tent2/Materials/'
BED_MI = '/Game/Polyana/Props/Bedroll/'


def build():
    mt = master('/Game/Polyana/Props/Tent2/Materials/M_Tent2_Worn', 1, True, 'cotton')
    mb = master('/Game/Polyana/Props/Bedroll/M_Bedroll_Worn', 0, False, 'wool')
    return mt.get_name(), mb.get_name()


def _set(mi_path, parent, tex_base, scan, sc):
    i = unreal.load_asset(mi_path)
    MEL.set_material_instance_parent(i, parent)
    MEL.clear_all_material_instance_parameters(i)
    for p, s in (('BaseTex', '_BC'), ('NormalTex', '_N_DX'), ('ORMTex', '_ORM')):
        MEL.set_material_instance_texture_parameter_value(i, p, unreal.load_asset(tex_base + s))
    for p, s in (('ScanBase', 'B'), ('ScanNormal', 'N'), ('ScanORM', 'ORM')):
        MEL.set_material_instance_texture_parameter_value(i, p, unreal.load_asset(SCAN[scan] + s))
    sc = dict(sc); sc.setdefault('ScanMean', SCAN_MEAN[scan])
    for k, v in sc.items():
        if isinstance(v, tuple): MEL.set_material_instance_vector_parameter_value(i, k, unreal.LinearColor(*v))
        else: MEL.set_material_instance_scalar_parameter_value(i, k, v)
    EAL.save_loaded_asset(i, False)
    return mi_path


def apply():
    mt = unreal.load_asset('/Game/Polyana/Props/Tent2/Materials/M_Tent2_Worn')
    mb = unreal.load_asset('/Game/Polyana/Props/Bedroll/M_Bedroll_Worn')
    r = []
    r.append(_set(TENT_MI + 'MI_Tent2_Outer', mt, TEX + 'Outer', 'cotton', {}))
    r.append(_set(TENT_MI + 'MI_Tent2_OuterPatch', mt, TEX + 'OuterPatch', 'cotton', {}))
    r.append(_set(TENT_MI + 'MI_Tent2_Door', mt, TEX + 'Door', 'cotton', {'ScanAlbedo': 0.4, 'BleachStrength': 0.0, 'DirtStrength': 0.5}))
    # ложа: без грязи по высоте (лежат внутри), пятна слабее; скан — шерсть / хлопок
    bed = {'DirtStrength': 0.0, 'BleachStrength': 0.0, 'StainStrength': 0.2, 'MacroStrength': 0.06,
           'StainTilingU': 0.4, 'StainTilingV': 1.0, 'MacroTilingU': 0.2, 'MacroTilingV': 0.4}
    r.append(_set(BED_MI + 'MI_Bed_Blanket', mb, BTEX + 'Blanket', 'wool', dict(bed, ScanTilingU=3.0, ScanTilingV=7.0, ScanAlbedo=0.7)))
    r.append(_set(BED_MI + 'MI_Bed_Tick', mb, BTEX + 'Tick', 'cotton', dict(bed, ScanTilingU=4.0, ScanTilingV=9.0, ScanAlbedo=0.6)))
    return r
