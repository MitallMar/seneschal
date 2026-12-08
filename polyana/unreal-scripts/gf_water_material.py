# gf_water_material.py - svoy material vody bolota (Substrate Single Layer Water), 08.12.2026.
# Pogloshchenie schitaet renderer po real'noy tolshchine vody (bufer glubiny), ne po WaterInfo:
# u Water_Material_Lake na Mesh Terrain glubina vykhodila nulevoy i dno bylo vidno naskvoz'.
# Ryaska - TopMaterialOpacity po karte T_GF_Duckweed (mirovye XY), sm. build(duckweed=True).
import unreal
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
MAT = '/Game/Polyana/Materials/M_GF_SwampWater'
NRM = '/Water/Textures/Normals/T_Water_TilingNormal_Waves_02'
DW_MASK = '/Game/Polyana/Terrain/Masks/T_GF_Duckweed'
DW_BC = '/Game/Polyana/Materials/Textures/T_Duckweed_BC'
EXTENT = 4000.0   # polovina uchastka, sm (karta ryaski 80x80 m)
_m = None

def node(cls, x, y, **props):
    e = MEL.create_material_expression(_m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e

def link(a, b, pin='', out=''):
    MEL.connect_material_expressions(a, out, b, pin)

def vec(name, x, y, rgba):
    return node(unreal.MaterialExpressionVectorParameter, x, y, parameter_name=name, default_value=unreal.LinearColor(*rgba), group='Water')

def scal(name, x, y, v):
    return node(unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=v, group='Water')

def build(duckweed=False):
    global _m
    if EAL.does_asset_exist(MAT):
        _m = unreal.load_asset(MAT)
        while True:
            ex = list(_m.get_editor_property('expressions')) if hasattr(_m, 'expressions') else []
            n = MEL.get_num_material_expressions(_m)
            if n == 0: break
            MEL.delete_all_material_expressions(_m)
            if MEL.get_num_material_expressions(_m) == n: break
    else:
        _m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(MAT.split('/')[-1], MAT.rsplit('/', 1)[0], unreal.Material, unreal.MaterialFactoryNew())
    _m.set_editor_property('used_with_water', True)
    _m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_OPAQUE)
    bsdf = node(unreal.MaterialExpressionSubstrateSingleLayerWaterBSDF, 0, 0)
    MEL.connect_material_property(bsdf, '', unreal.MaterialProperty.MP_FRONT_MATERIAL)
    ext = vec('Extinction', -600, 300, (1.6, 2.4, 3.6, 1))  # 08.12: bylo 0.12/0.18/0.30 - dnem skvoz' vodu bylo vidno svetloe dno (buraya mut'); torf - chyornaya voda
    alb = vec('Albedo', -600, 400, (0.008, 0.006, 0.004, 1))  # 08.12: bylo 0.20/0.12/0.05 - sverkhu voda svetilas' oranzhevym 'peskom'
    pg = scal('PhaseG', -600, 500, 0.1)
    link(ext, bsdf, 'WaterExtinction'); link(alb, bsdf, 'WaterAlbedo'); link(pg, bsdf, 'WaterPhaseG')
    # staryy vyvod SLW nuzhen sheyderu trassirovki luchey (GetSingleLayerWaterMaterialOutput*) i pri Substrate
    slw = node(unreal.MaterialExpressionSingleLayerWaterMaterialOutput, 0, 500)
    sca = node(unreal.MaterialExpressionMultiply, -300, 450); link(ext, sca, 'A', 'RGB'); link(alb, sca, 'B', 'RGB')
    absn = node(unreal.MaterialExpressionSubtract, -300, 550); link(ext, absn, 'A', 'RGB'); link(sca, absn, 'B')
    link(sca, slw, 'ScatteringCoefficients'); link(absn, slw, 'AbsorptionCoefficients'); link(pg, slw, 'PhaseG')
    link(scal('Specular', -600, 100, 0.5), bsdf, 'Specular')
    rough_w = scal('Roughness', -900, 160, 0.03)
    # normal: tayl po mirovym XY, medlennyy sdvig, oslablenie k ploskosti
    wp = node(unreal.MaterialExpressionWorldPosition, -1700, 600)
    mask_xy = node(unreal.MaterialExpressionComponentMask, -1550, 600, r=True, g=True, b=False, a=False)
    link(wp, mask_xy)
    sc = node(unreal.MaterialExpressionDivide, -1400, 600, const_b=650.0); link(mask_xy, sc, 'A')
    t = node(unreal.MaterialExpressionTime, -1550, 700)
    sp = node(unreal.MaterialExpressionMultiply, -1400, 700, const_b=0.004); link(t, sp, 'A')
    uv = node(unreal.MaterialExpressionAdd, -1250, 650); link(sc, uv, 'A'); link(sp, uv, 'B')
    tex = node(unreal.MaterialExpressionTextureSample, -1100, 650, texture=unreal.load_asset(NRM), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    link(uv, tex, 'UVs')
    flat = node(unreal.MaterialExpressionConstant3Vector, -1100, 850, constant=unreal.LinearColor(0, 0, 1, 1))
    ns = scal('NormalStrength', -1100, 950, 0.06)
    nl = node(unreal.MaterialExpressionLinearInterpolate, -850, 700); link(flat, nl, 'A'); link(tex, nl, 'B'); link(ns, nl, 'Alpha')
    base_w = vec('WaterSurfaceColor', -900, -100, (0.01, 0.008, 0.005, 1))
    if not duckweed:
        link(base_w, bsdf, 'BaseColor'); link(rough_w, bsdf, 'Roughness'); link(nl, bsdf, 'Normal')
        top = node(unreal.MaterialExpressionConstant, -600, 600, r=0.0); link(top, bsdf, 'TopMaterialOpacity')
    else:
        # karta ryaski: UV = (mirovye XY + EXTENT) / (2*EXTENT); stolbets = X, stroka = Y (kak u masok)
        off = node(unreal.MaterialExpressionAdd, -1400, 1000, const_b=EXTENT); link(mask_xy, off, 'A')
        muv = node(unreal.MaterialExpressionDivide, -1250, 1000, const_b=2 * EXTENT); link(off, muv, 'A')
        mtex = node(unreal.MaterialExpressionTextureSample, -1100, 1000, texture=unreal.load_asset(DW_MASK), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
        link(muv, mtex, 'UVs')
        tsc = node(unreal.MaterialExpressionDivide, -1250, 1200, const_b=45.0); link(mask_xy, tsc, 'A')
        dtex = node(unreal.MaterialExpressionTextureSample, -1100, 1200, texture=unreal.load_asset(DW_BC))
        link(tsc, dtex, 'UVs')
        cov = node(unreal.MaterialExpressionMultiply, -900, 1100); link(mtex, cov, 'A', 'R'); link(dtex, cov, 'B', 'A')
        amt = scal('DuckweedAmount', -900, 1250, 1.0)
        cov2 = node(unreal.MaterialExpressionMultiply, -750, 1100); link(cov, cov2, 'A'); link(amt, cov2, 'B')
        sat = node(unreal.MaterialExpressionSaturate, -600, 1100); link(cov2, sat)
        link(sat, bsdf, 'TopMaterialOpacity')
        bc = node(unreal.MaterialExpressionLinearInterpolate, -600, -100); link(base_w, bc, 'A'); link(dtex, bc, 'B', 'RGB'); link(sat, bc, 'Alpha')
        link(bc, bsdf, 'BaseColor')
        rd = scal('DuckweedRoughness', -900, 250, 0.55)
        rl = node(unreal.MaterialExpressionLinearInterpolate, -600, 200); link(rough_w, rl, 'A'); link(rd, rl, 'B'); link(sat, rl, 'Alpha')
        link(rl, bsdf, 'Roughness')
        nl2 = node(unreal.MaterialExpressionLinearInterpolate, -600, 700); link(nl, nl2, 'A'); link(flat, nl2, 'B'); link(sat, nl2, 'Alpha')
        link(nl2, bsdf, 'Normal')
    MEL.recompile_material(_m)
    EAL.save_loaded_asset(_m, False)
    return _m

def assign(mat=MAT):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    lake = [a for a in eas.get_all_level_actors() if a.get_actor_label() == 'GF_SwampLake'][0]
    lake.modify()
    wc = lake.get_component_by_class(unreal.WaterBodyComponent)
    wc.set_editor_property('water_material', unreal.load_asset(mat))
    try:
        wc.update_material_instances()
    except Exception:
        pass
    return wc.get_water_material().get_path_name()
