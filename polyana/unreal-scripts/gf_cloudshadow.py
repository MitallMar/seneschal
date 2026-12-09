# -*- coding: utf-8 -*-
"""Полянка — тени облаков на лесу через light function солнца (09.12.2026).

Почему не тени объёмных облаков: при солнце 9° луч до земли проходит сквозь слой облаков
по горизонтали на 6–25 км и пересекает несколько облаков — тень выходит ровным потемнением,
пятен нет (проверено рендерами c4–c9). Здесь маска пятен своя: тайлящаяся текстура
T_GF_CloudShadow (генератор gen_cloudshadow.py), спроецированная на землю вдоль луча солнца,
вытянутая по азимуту солнца и плывущая по ветру.

    import gf_cloudshadow as CS
    CS.build()          # один раз: текстура + материал + экземпляр
    CS.apply()          # включить на солнце (SunDir берётся из актора света)
    CS.apply(on=False)  # выключить
"""
import unreal

SRC_PNG = 'C:/Polyana/Export/Sky/T_GF_CloudShadow.png'
DIR = '/Game/Polyana/Sky'
TEX = DIR + '/T_GF_CloudShadow'
MAT = DIR + '/M_GF_CloudShadow'
MI = DIR + '/MI_GF_CloudShadow'

# принятые значения (подбор 09.12, см. документ «Полянка — облака и их тени»)
CS = dict(
    tile=400000.0,      # размер тайла маски поперёк солнца, см (облака ~0,5 км)
    stretch=0.4,        # сжатие координаты вдоль азимута солнца (<1 — пятна вытянуты от солнца)
    coverage=0.35,      # доля земли в тени облаков
    soft=0.08,          # мягкость края (в долях распределения маски)
    dark=0.3,           # остаток прямого солнца в тени
    wind=(600.0, 210.0),  # снос пятен, см/с (мировые X, Y)
    fade=3000000.0,     # дальность действия маски, см
)

HLSL = r'''
float3 L = normalize(SunDir);
float2 g = WP.xy - WP.z * L.xy / max(L.z, 0.05);
g -= Wind.xy * T;
float2 a = normalize(L.xy + float2(1e-5, 0));
float along = dot(g, a);
float across = dot(g, float2(-a.y, a.x));
float2 uv = float2(across, along * Stretch) / Tile;
float n = Texture2DSample(Tex, TexSampler, uv).r;
float m = smoothstep(1.0 - Coverage - Soft, 1.0 - Coverage + Soft, n);
return lerp(1.0, Dark, m);
'''


def _sun():
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_class().get_name() == 'DirectionalLight':
            return a
    raise RuntimeError('нет DirectionalLight')


def import_texture():
    t = unreal.AssetImportTask()
    t.filename = SRC_PNG
    t.destination_path = DIR
    t.destination_name = TEX.split('/')[-1]
    t.automated = True
    t.replace_existing = True
    t.save = False
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    tex = unreal.load_asset(TEX)
    tex.set_editor_property('srgb', False)
    tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_GRAYSCALE)
    tex.set_editor_property('address_x', unreal.TextureAddress.TA_WRAP)
    tex.set_editor_property('address_y', unreal.TextureAddress.TA_WRAP)
    unreal.EditorAssetLibrary.save_loaded_asset(tex, False)
    print('texture', tex.blueprint_get_size_x(), tex.get_editor_property('compression_settings'))
    return tex


def _expr(m, cls, x, y, **props):
    e = unreal.MaterialEditingLibrary.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def build_material(tex=None):
    MEL = unreal.MaterialEditingLibrary
    lib = unreal.EditorAssetLibrary
    tex = tex or unreal.load_asset(TEX)
    if lib.does_asset_exist(MI):
        lib.delete_asset(MI)
    if lib.does_asset_exist(MAT):
        lib.delete_asset(MAT)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(MAT.split('/')[-1], DIR, unreal.Material,
                                                                unreal.MaterialFactoryNew())
    m.set_editor_property('material_domain', unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    wp = _expr(m, unreal.MaterialExpressionWorldPosition, -900, -300)
    tm = _expr(m, unreal.MaterialExpressionTime, -900, -200)
    to = _expr(m, unreal.MaterialExpressionTextureObject, -900, -100, texture=tex,
               sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    sd = _expr(m, unreal.MaterialExpressionVectorParameter, -900, 0, parameter_name='SunDir',
               default_value=unreal.LinearColor(-0.33, 0.93, 0.16, 0))
    wd = _expr(m, unreal.MaterialExpressionVectorParameter, -900, 150, parameter_name='Wind',
               default_value=unreal.LinearColor(CS['wind'][0], CS['wind'][1], 0, 0))
    sc = {}
    for i, (nm, v) in enumerate((('Tile', CS['tile']), ('Stretch', CS['stretch']), ('Coverage', CS['coverage']),
                                 ('Soft', CS['soft']), ('Dark', CS['dark']))):
        sc[nm] = _expr(m, unreal.MaterialExpressionScalarParameter, -900, 300 + i * 100, parameter_name=nm,
                       default_value=v)
    cu = _expr(m, unreal.MaterialExpressionCustom, -400, 0, code=HLSL,
               output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, description='CloudShadow')
    names = ['WP', 'T', 'Tex', 'SunDir', 'Wind', 'Tile', 'Stretch', 'Coverage', 'Soft', 'Dark']
    ins = []
    for nm in names:
        ci = unreal.CustomInput()
        ci.set_editor_property('input_name', nm)
        ins.append(ci)
    cu.set_editor_property('inputs', ins)
    src = [wp, tm, to, sd, wd, sc['Tile'], sc['Stretch'], sc['Coverage'], sc['Soft'], sc['Dark']]
    for nm, e in zip(names, src):
        MEL.connect_material_expressions(e, '', cu, nm)
    MEL.connect_material_property(cu, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    lib.save_loaded_asset(m, False)
    mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(MI.split('/')[-1], DIR,
                                                                 unreal.MaterialInstanceConstant,
                                                                 unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property('parent', m)
    lib.save_loaded_asset(mi, False)
    print('material', MAT, MI)
    return m, mi


def build():
    tex = import_texture()
    return build_material(tex)


def apply(on=True, **kw):
    s = dict(CS); s.update(kw)
    sun = _sun()
    lc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    sun.modify()
    if not on:
        lc.set_editor_property('light_function_material', None)
        print('cloud shadow off')
        return
    mi = unreal.load_asset(MI)
    MEL = unreal.MaterialEditingLibrary
    f = sun.get_actor_forward_vector()          # куда светит; к солнцу — обратно
    MEL.set_material_instance_vector_parameter_value(mi, 'SunDir', unreal.LinearColor(-f.x, -f.y, -f.z, 0))
    MEL.set_material_instance_vector_parameter_value(mi, 'Wind', unreal.LinearColor(s['wind'][0], s['wind'][1], 0, 0))
    for nm, k in (('Tile', 'tile'), ('Stretch', 'stretch'), ('Coverage', 'coverage'), ('Soft', 'soft'),
                  ('Dark', 'dark')):
        MEL.set_material_instance_scalar_parameter_value(mi, nm, s[k])
    unreal.EditorAssetLibrary.save_loaded_asset(mi, False)
    lc.set_editor_property('light_function_material', mi)
    lc.set_editor_property('light_function_fade_distance', s['fade'])
    lc.set_editor_property('disabled_brightness', 1.0 - s['coverage'] * (1.0 - s['dark']))
    print('cloud shadow', s, 'sun', (-f.x, -f.y, -f.z))
    return s
