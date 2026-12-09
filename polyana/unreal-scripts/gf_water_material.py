# gf_water_material.py - svoy material vody bolota (Substrate Single Layer Water), 08.12.2026.
# Pogloshchenie schitaet renderer po real'noy tolshchine vody (bufer glubiny), ne po WaterInfo:
# u Water_Material_Lake na Mesh Terrain glubina vykhodila nulevoy i dno bylo vidno naskvoz'.
# Ryaska - TopMaterialOpacity po karte T_GF_Duckweed (mirovye XY), sm. build(duckweed=True).
# v2 (09.12.2026): rvanyy kray (DuckweedEdgeBreak), pyatna staroy ryaski (DuckweedOld), ottenok (DuckweedTint).
import unreal
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
MAT = '/Game/Polyana/Materials/M_GF_SwampWater'
NRM = '/Water/Textures/Normals/T_Water_TilingNormal_Waves_02'
DW_MASK = '/Game/Polyana/Terrain/Masks/T_GF_Duckweed'
DW_BC = '/Game/Polyana/Materials/Textures/T_Duckweed_BC'
EXTENT = 4000.0   # polovina uchastka, sm (karta ryaski 80x80 m)
# ryab' (08.12.2026): tablitsa naklona volny ot vspleska (gf_ripple_lut.py) i karta, gde mogut byt' krugi (gf_ripple_spawn.py)
RIP_LUT = '/Game/Polyana/Materials/Textures/T_GF_RippleLUT'
RIP_SPAWN = '/Game/Polyana/Materials/Textures/T_GF_RippleSpawn'
RIP_REGION = (-2800.0, 2800.0, 800.0, 3600.0)   # oblast' karty RippleSpawn, sm (x0, x1, y0, y1)
# Krugi: uchastok delitsya na yacheyki; v kazhdoy svoy period i faza (hesh), v kazhdom periode
# s veroyatnost'yu Chance x ves karty - odin vsplesk v sluchaynoy tochke yacheyki. Bez dannykh,
# determinirovanno ot vremeni (odinakovo v kazhdom rendere). Proverka sosedey 3x3: radius
# kruga (do 160 sm) men'she yacheyki (250 sm).
RIP_HLSL = r'''
struct RipFn {
  float H(int cx, int cy, int n, uint salt) {
    uint s = (uint)(cx + 4096) * 1973u + (uint)(cy + 4096) * 9277u + (uint)(n + 1048576) * 26699u + salt * 83492791u;
    s ^= s >> 16; s *= 0x7feb352du; s ^= s >> 15; s *= 0x846ca68bu; s ^= s >> 16;
    return (float)(s & 0x00ffffffu) / 16777216.0;
  }
};
RipFn F;
float2 fp2 = abs(ddx(WP)) + abs(ddy(WP));
float fp = max(max(fp2.x, fp2.y), 0.001);
float2 g = 0;
int2 c0 = (int2)floor(WP / Cell);
float tnow = RipTime + TimeOffset;
[loop] for (int j = -1; j <= 1; j++) {
  [loop] for (int i = -1; i <= 1; i++) {
    int cx = c0.x + i; int cy = c0.y + j;
    float per = lerp(PeriodMin, PeriodMax, F.H(cx, cy, 0, 1u));
    float tt = tnow + F.H(cx, cy, 0, 2u) * per;
    float nf = floor(tt / per);
    int n = (int)nf;
    float tau = tt - nf * per;
    float2 p = (float2(cx, cy) + float2(0.1, 0.1) + 0.8 * float2(F.H(cx, cy, n, 4u), F.H(cx, cy, n, 5u))) * Cell;
    float2 suv = saturate((p - Region.xy) / (Region.zw - Region.xy));
    float4 sp = Spawn.SampleLevel(SpawnSampler, suv, 0);
    float big = (F.H(cx, cy, n, 6u) < BigShare * sp.g) ? 1.0 : 0.0;
    float rmax = lerp(80.0, 160.0, big);
    float tmax = lerp(3.0, 5.0, big);
    float2 d = WP - p;
    float r = length(d);
    float on = (F.H(cx, cy, n, 3u) < Chance * sp.r) ? 1.0 : 0.0;
    on *= (tau < tmax) ? 1.0 : 0.0;
    on *= (r < rmax) ? 1.0 : 0.0;
    if (on > 0.5) {
      float u = r / rmax;
      float v = clamp(tau / tmax, 0.5 / 256.0, 1.0 - 0.5 / 256.0);
      // chetverti tablitsy: malyy rezkiy / malyy gladkiy / krupnyy rezkiy / krupnyy gladkiy (bez mipov!)
      float vs = (v + 2.0 * big) * 0.25;
      float e1 = Lut.SampleLevel(LutSampler, float2(u, vs), 0).r;
      float e2 = Lut.SampleLevel(LutSampler, float2(u, vs + 0.25), 0).r;
      float smf = saturate((fp - SharpPx) / SharpPx);
      float s = (lerp(e1, e2, smf) * 2.0 - 1.0) * 0.6;
      float amp = lerp(0.6, 1.0, F.H(cx, cy, n, 7u)) * lerp(1.0, BigStrength, big);
      g += s * amp * d / max(r, 0.01);
    }
  }
}
g *= Strength;
return normalize(float3(BaseN.xy - g, BaseN.z));
'''
RIP_PARAMS = [  # imya, znachenie po umolchaniyu
    ('RippleCell', 250.0), ('RipplePeriodMin', 6.0), ('RipplePeriodMax', 18.0), ('RippleChance', 0.4),
    ('RippleBigShare', 0.25), ('RippleBigStrength', 1.5), ('RippleStrength', 1.0), ('RippleTimeOffset', 0.0),
    ('RippleSharpPx', 0.4),   # razmer piksela na vode (sm), do kotorogo vidny melkie kapillyarnye kol'tsa
]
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

def ripple_normal(base_n, wp_xy, x=-850, y=1500):
    # Custom-uzel: nakladyvaet krugi na normal' base_n (tangent ~ mirovye XY u ploskoy vody)
    c = node(unreal.MaterialExpressionCustom, x, y)
    c.set_editor_property('code', RIP_HLSL)
    c.set_editor_property('description', 'GF_Ripples')
    c.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    names = ['BaseN', 'WP', 'RipTime', 'Lut', 'Spawn', 'Region', 'Cell', 'PeriodMin', 'PeriodMax', 'Chance',
             'BigShare', 'BigStrength', 'Strength', 'TimeOffset', 'SharpPx']
    ins = []
    for nm in names:
        ci = unreal.CustomInput()
        ci.set_editor_property('input_name', nm)
        ins.append(ci)
    c.set_editor_property('inputs', ins)
    link(base_n, c, 'BaseN')
    link(wp_xy, c, 'WP')
    link(node(unreal.MaterialExpressionTime, x - 300, y + 100), c, 'RipTime')  # vkhod 'Time' konfliktuet s dvizhkom (vremya prikhodilo isporchennym)
    lut = node(unreal.MaterialExpressionTextureObject, x - 300, y + 200, texture=unreal.load_asset(RIP_LUT),
               sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    link(lut, c, 'Lut')
    spn = node(unreal.MaterialExpressionTextureObject, x - 300, y + 300, texture=unreal.load_asset(RIP_SPAWN),
               sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    link(spn, c, 'Spawn')
    x0, x1, y0, y1 = RIP_REGION
    reg = node(unreal.MaterialExpressionVectorParameter, x - 300, y + 400, parameter_name='RippleRegion',
               default_value=unreal.LinearColor(x0, y0, x1, y1), group='Ripples')
    link(reg, c, 'Region', 'RGBA')
    pins = dict(RippleCell='Cell', RipplePeriodMin='PeriodMin', RipplePeriodMax='PeriodMax', RippleChance='Chance',
                RippleBigShare='BigShare', RippleBigStrength='BigStrength', RippleStrength='Strength',
                RippleTimeOffset='TimeOffset', RippleSharpPx='SharpPx')
    for k, (pn, dv) in enumerate(RIP_PARAMS):
        p = node(unreal.MaterialExpressionScalarParameter, x - 300, y + 500 + 60 * k, parameter_name=pn,
                 default_value=dv, group='Ripples')
        link(p, c, pins[pn])
    return c

def build(duckweed=False, ripples=False):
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
    ns = scal('NormalStrength', -1100, 950, 0.03)  # 08.12: bylo 0.06 - otrazheniya rvalis'; 0.02 - pochti stoyachaya voda
    nl = node(unreal.MaterialExpressionLinearInterpolate, -850, 700); link(flat, nl, 'A'); link(tex, nl, 'B'); link(ns, nl, 'Alpha')
    if ripples:
        nl = ripple_normal(nl, mask_xy)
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
        # v2 (09.12): rvanyy kray - vtoroe chtenie toy zhe tekstury v drugom masshtabe (17 sm, sdvig) kak shum;
        # na krayu pyatna (maska < 1) ryaska redeet otdel'nymi listkami, a ne stanovitsya poluprozrachnoy
        tsc2 = node(unreal.MaterialExpressionDivide, -1400, 1400, const_b=17.0); link(mask_xy, tsc2, 'A')
        tof2 = node(unreal.MaterialExpressionAdd, -1250, 1400); link(tsc2, tof2, 'A')
        link(node(unreal.MaterialExpressionConstant2Vector, -1400, 1500, r=0.37, g=0.71), tof2, 'B')
        ntex = node(unreal.MaterialExpressionTextureSample, -1100, 1400, texture=unreal.load_asset(DW_BC))
        link(tof2, ntex, 'UVs')
        ef = scal('DuckweedEdgeBreak', -1100, 1550, 0.85)
        nmul = node(unreal.MaterialExpressionMultiply, -950, 1450); link(ntex, nmul, 'A', 'A'); link(ef, nmul, 'B')
        thr = node(unreal.MaterialExpressionOneMinus, -800, 1450); link(nmul, thr)
        mk = node(unreal.MaterialExpressionMultiply, -950, 1000, const_b=1.3); link(mtex, mk, 'A', 'R')
        ed = node(unreal.MaterialExpressionSubtract, -650, 1000); link(mk, ed, 'A'); link(thr, ed, 'B')
        ed3 = node(unreal.MaterialExpressionMultiply, -500, 1000, const_b=3.0); link(ed, ed3, 'A')
        edge = node(unreal.MaterialExpressionSaturate, -350, 1000); link(ed3, edge)
        cov = node(unreal.MaterialExpressionMultiply, -900, 1100); link(edge, cov, 'A'); link(dtex, cov, 'B', 'A')
        amt = scal('DuckweedAmount', -900, 1250, 1.0)
        cov2 = node(unreal.MaterialExpressionMultiply, -750, 1100); link(cov, cov2, 'A'); link(amt, cov2, 'B')
        sat = node(unreal.MaterialExpressionSaturate, -600, 1100); link(cov2, sat)
        link(sat, bsdf, 'TopMaterialOpacity')
        # v2: krupnye pyatna staroy, temnee i buree ryaski (shum v mirovykh koordinatakh, ~2,5 m) - sverkhu ne sploshnoy list
        mn = node(unreal.MaterialExpressionNoise, -1100, -300, scale=0.004, levels=3, output_min=0.0, output_max=1.0,
                  noise_function=unreal.NoiseFunction.NOISEFUNCTION_VALUE_ALU)
        link(wp, mn, 'Position')
        dk = vec('DuckweedOld', -1100, -450, (0.55, 0.50, 0.32, 1))
        one = node(unreal.MaterialExpressionConstant3Vector, -950, -500, constant=unreal.LinearColor(1, 1, 1, 1))
        var = node(unreal.MaterialExpressionLinearInterpolate, -800, -400); link(dk, var, 'A', 'RGB'); link(one, var, 'B'); link(mn, var, 'Alpha')
        tint = vec('DuckweedTint', -800, -550, (1.0, 1.0, 1.0, 1))
        dcol = node(unreal.MaterialExpressionMultiply, -650, -350); link(dtex, dcol, 'A', 'RGB'); link(var, dcol, 'B')
        dcol2 = node(unreal.MaterialExpressionMultiply, -550, -450); link(dcol, dcol2, 'A'); link(tint, dcol2, 'B', 'RGB')
        bc = node(unreal.MaterialExpressionLinearInterpolate, -600, -100); link(base_w, bc, 'A'); link(dcol2, bc, 'B'); link(sat, bc, 'Alpha')
        link(bc, bsdf, 'BaseColor')
        rd = scal('DuckweedRoughness', -900, 250, 0.55)
        rl = node(unreal.MaterialExpressionLinearInterpolate, -600, 200); link(rough_w, rl, 'A'); link(rd, rl, 'B'); link(sat, rl, 'Alpha')
        link(rl, bsdf, 'Roughness')
        nl2 = node(unreal.MaterialExpressionLinearInterpolate, -600, 700); link(nl, nl2, 'A'); link(flat, nl2, 'B'); link(sat, nl2, 'Alpha')
        link(nl2, bsdf, 'Normal')
    MEL.recompile_material(_m)
    EAL.save_loaded_asset(_m, False)
    return _m

def tune(**kw):
    # pomenyat' znacheniya parametrov po umolchaniyu bez peresborki grafa: tune(RippleChance=1.0, RipplePeriodMin=4)
    m = unreal.load_asset(MAT)
    done = {}
    for e in unreal.MaterialEditingLibrary.get_material_expressions(m) if hasattr(unreal.MaterialEditingLibrary, 'get_material_expressions') else []:
        if isinstance(e, unreal.MaterialExpressionScalarParameter):
            pn = str(e.get_editor_property('parameter_name'))
            if pn in kw:
                e.set_editor_property('default_value', float(kw[pn])); done[pn] = kw[pn]
    if len(done) < len(kw):
        # zapasnoy put': pereberom vse ob'ekty-vyrazheniya materiala
        for e in unreal.ObjectIterator(unreal.MaterialExpressionScalarParameter) if hasattr(unreal, 'ObjectIterator') else []:
            if e.get_outer() == m:
                pn = str(e.get_editor_property('parameter_name'))
                if pn in kw and pn not in done:
                    e.set_editor_property('default_value', float(kw[pn])); done[pn] = kw[pn]
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m, False)
    return done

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
