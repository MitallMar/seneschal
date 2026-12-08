# Сборка материала земли «Великий лес» (Mesh Terrain) из сканов Megascans. 08.12.2026.
# Слои проецируются сверху по мировым XY, нормали — в мировом пространстве (TangentSpaceNormal = False).
# Переходы — по картам высоты (height blend). Каналы: Grass, Mud, Moss, Path из MPD_GreatForest.
import unreal
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
MAT = '/Game/Polyana/Terrain/M_GreatForest_Ground'
MPD = '/Game/Polyana/Terrain/MPD_GreatForest'
S = '/Game/Fab/Megascans/Surfaces/'
LAYERS = {   # имя: (папка, код, размер тайла см)
    'Needles':    ('Pine_Needles_rmsivop0', 'rmsivop0', 40.0),
    'DryNeedles': ('Dried_Pine_Needles_sexhcedf0', 'sexhcedf0', 43.0),
    'Floor':      ('Forest_Floor_vl1kdgpfw', 'vl1kdgpfw', 300.0),
    'Grass':      ('Mossy_Ground_umilae2n', 'umilae2n', 200.0),
    'Moss':       ('Mossy_Forest_Floor_vfylbge', 'vfylbge', 100.0),
    'Mud':        ('Soil_Mud_pjuuP0', 'pjuuP0', 100.0),
    'Swamp':      ('Mossy_Swamp_Ground_umphfdgdy', 'umphfdgdy', 100.0),
    'Path':       ('Forest_Path_ugsnfawlw', 'ugsnfawlw', 200.0),
}
_m = None
_y = [0]

def node(cls, x=None, y=None, **props):
    if y is None:
        _y[0] += 60; y = _y[0]
    e = MEL.create_material_expression(_m, cls, -2000 if x is None else x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e

def link(a, b, pin='', out=''):
    MEL.connect_material_expressions(a, out, b, pin)

def op(cls, a, b=None, cb=None, out_a='', out_b=''):
    e = node(cls)
    link(a, e, 'A', out_a)
    if b is not None: link(b, e, 'B', out_b)
    elif cb is not None: e.set_editor_property('const_b', cb)
    return e

def scalar(name, v):
    return node(unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=v, group='Ground')

def lerp(a, b, alpha, out_a='', out_b=''):
    e = node(unreal.MaterialExpressionLinearInterpolate)
    link(a, e, 'A', out_a); link(b, e, 'B', out_b); link(alpha, e, 'Alpha')
    return e

def sat(a):
    e = node(unreal.MaterialExpressionSaturate); link(a, e, ''); return e

def sampler_type(t):
    c = t.get_editor_property('compression_settings')
    T = unreal.MaterialSamplerType
    if c == unreal.TextureCompressionSettings.TC_NORMALMAP: return T.SAMPLERTYPE_NORMAL
    if c == unreal.TextureCompressionSettings.TC_MASKS: return T.SAMPLERTYPE_MASKS
    if c == unreal.TextureCompressionSettings.TC_ALPHA: return T.SAMPLERTYPE_ALPHA
    if c == unreal.TextureCompressionSettings.TC_GRAYSCALE:
        return T.SAMPLERTYPE_GRAYSCALE if t.get_editor_property('srgb') else T.SAMPLERTYPE_LINEAR_GRAYSCALE
    return T.SAMPLERTYPE_COLOR if t.get_editor_property('srgb') else T.SAMPLERTYPE_LINEAR_COLOR

def layer(name, xy):
    folder, code, tile = LAYERS[name]
    uv = op(unreal.MaterialExpressionDivide, xy, scalar(name + '_Tile', tile))
    out = {}
    for suf in ['B', 'N', 'ORM', 'H']:
        t = unreal.load_asset('%s%s/High/%s_tier_1/Textures/T_%s_4K_%s' % (S, folder, code, code, suf))
        s = node(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name='%s_%s' % (name, suf), texture=t,
                 sampler_type=sampler_type(t), sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS, group=name)
        link(uv, s, 'UVs')
        out[suf] = s
    return out

class L:
    """Слой: цвет, нормаль, шероховатость, AO, высота — каждое как (узел, имя выхода)."""
    def __init__(self, s=None, **kw):
        if s:
            self.b = (s['B'], 'RGB'); self.n = (s['N'], 'RGB'); self.r = (s['ORM'], 'G'); self.ao = (s['ORM'], 'R'); self.h = (s['H'], 'A' if s['H'].get_editor_property('sampler_type') == unreal.MaterialSamplerType.SAMPLERTYPE_ALPHA else 'R')
        for k, v in kw.items(): setattr(self, k, v)

def hblend(lo, hi, mask, mask_out='', sharp=4.0, hw=0.6):
    """Смешивание по высоте: верхний слой сначала проступает на своих буграх."""
    d = op(unreal.MaterialExpressionSubtract, hi.h[0], lo.h[0], out_a=hi.h[1], out_b=lo.h[1])   # Hhi - Hlo
    a = op(unreal.MaterialExpressionMultiply, d, cb=hw)
    a = op(unreal.MaterialExpressionAdd, a, mask, out_b=mask_out)
    a = op(unreal.MaterialExpressionAdd, a, cb=-0.5)
    a = op(unreal.MaterialExpressionMultiply, a, cb=sharp)
    a = sat(op(unreal.MaterialExpressionAdd, a, cb=0.5))
    return L(b=(lerp(lo.b[0], hi.b[0], a, lo.b[1], hi.b[1]), ''), n=(lerp(lo.n[0], hi.n[0], a, lo.n[1], hi.n[1]), ''),
             r=(lerp(lo.r[0], hi.r[0], a, lo.r[1], hi.r[1]), ''), ao=(lerp(lo.ao[0], hi.ao[0], a, lo.ao[1], hi.ao[1]), ''),
             h=(lerp(lo.h[0], hi.h[0], a, lo.h[1], hi.h[1]), '')), a

def noise(scale, lo, hi):
    return node(unreal.MaterialExpressionNoise, scale=scale, output_min=lo, output_max=hi, levels=3, quality=1,
                noise_function=unreal.NoiseFunction.NOISEFUNCTION_GRADIENT_ALU)

def build():
    global _m
    _m = unreal.load_asset(MAT)
    # delete_all_material_expressions чистит не всё — удаляем поштучно, пока не опустеет
    for _ in range(5):
        ex = list(MEL.get_material_expressions(_m))
        if not ex: break
        for e in ex: MEL.delete_material_expression(_m, e)
    _y[0] = -2000
    mpd = unreal.load_asset(MPD)
    wp = node(unreal.MaterialExpressionWorldPosition)
    xy = node(unreal.MaterialExpressionComponentMask, r=True, g=True, b=False, a=False)
    link(wp, xy, '')
    lay = {n: L(layer(n, xy)) for n in LAYERS}
    res = node(unreal.MaterialExpressionMeshPartitionResource)
    ch = {}
    for c in ['Grass', 'Mud', 'Moss', 'Path']:
        s = node(unreal.MaterialExpressionMeshPartitionChannelSample, mesh_partition_definition=mpd, channel=c)
        link(res, s, 'ChannelTextureInput')
        ch[c] = s
    # основа: свежая хвоя -> сухая хвоя пятнами -> голая подстилка местами
    base, _ = hblend(lay['Needles'], lay['DryNeedles'], noise(0.004, -0.2, 1.2))
    base, _ = hblend(base, lay['Floor'], noise(0.0025, -2.2, 0.55))   # серая подстилка — редкими пятнами
    # грязь: чёрная жижа вперемешку с болотной землёй
    mudl, _ = hblend(lay['Mud'], lay['Swamp'], noise(0.006, -0.3, 1.1))
    tint = node(unreal.MaterialExpressionVectorParameter, parameter_name='Mud_Tint', default_value=unreal.LinearColor(0.62, 0.54, 0.48, 1), group='Ground')
    mudl.b = (op(unreal.MaterialExpressionMultiply, mudl.b[0], tint, out_a=mudl.b[1]), '')   # чёрно-бурая жижа
    g, _ = hblend(base, lay['Grass'], ch['Grass'])
    g, _ = hblend(g, lay['Moss'], ch['Moss'])
    g, wet = hblend(g, mudl, ch['Mud'], sharp=3.0)
    g, _ = hblend(g, lay['Path'], ch['Path'], sharp=3.0)
    # мокрость в грязи: темнее и гладче (скользкий спуск)
    wetk = op(unreal.MaterialExpressionMultiply, wet, scalar('Wet_Amount', 0.9))
    dark = lerp(g.b[0], op(unreal.MaterialExpressionMultiply, g.b[0], scalar('Wet_Darken', 0.5)), wetk)
    # 08.12: nizhniy predel sherokhovatosti - tol'ko dlya sukhoy zemli; mokraya gryaz' - glyanets
    rough_dry = op(unreal.MaterialExpressionMax, g.r[0], scalar('Roughness_Min', 0.22), out_a=g.r[1])
    rough = lerp(rough_dry, op(unreal.MaterialExpressionMultiply, rough_dry, scalar('Wet_Roughness', 0.25)), wetk)
    # luzhitsy: pyatnami po shumu tam, gde gryaz' samaya mokraya - pochti zerkalo, temnee, normal' rovnaya
    pz = op(unreal.MaterialExpressionMultiply, wetk, noise(0.012, 0.0, 1.6))
    pz = sat(op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionAdd, pz, cb=-0.75), scalar('Puddle_Sharp', 5.0)))
    pz = op(unreal.MaterialExpressionMultiply, pz, scalar('Puddle_Amount', 1.0))
    dark = lerp(dark, op(unreal.MaterialExpressionMultiply, dark, scalar('Puddle_Darken', 0.55)), pz)
    rough = lerp(rough, scalar('Puddle_Roughness', 0.04), pz)
    ds = node(unreal.MaterialExpressionDesaturation)
    link(dark, ds, ''); link(scalar('Desaturate', 0.25), ds, 'Fraction')
    bc = op(unreal.MaterialExpressionMultiply, ds, scalar('Brightness', 0.75))
    up = node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(0, 0, 1, 1))
    nrm0 = lerp(g.n[0], up, pz, g.n[1])
    nrm = node(unreal.MaterialExpressionNormalize); link(nrm0, nrm, '')
    MEL.connect_material_property(bc, '', unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(nrm, '', unreal.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(g.ao[0], '', unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    _m.set_editor_property('tangent_space_normal', False)
    MEL.recompile_material(_m)
    EAL.save_loaded_asset(_m, False)
    return MEL.get_num_material_expressions(_m)
