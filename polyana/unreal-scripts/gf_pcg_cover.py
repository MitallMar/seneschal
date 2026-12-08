# Полянка «Великий лес» — граф PCG напочвенного покрова (08.12.2026).
# Запуск в Unreal: import gf_pcg_cover as G; G.build(); затем ExecuteGraphInstance на PCG_GF_Cover.
# Схема: Mesh Partition Query (каналы земли) → семплер → для каждого растения:
#   шум в $Density (0..1) → оставить точку, если канал растения ≥ $Density (доля = значение канала)
#   → поворот/масштаб/посадка → (разрежение крупных) → разбивка по вариантам → спавнер.
# Карты растений (каналы Bilberry/Bracken/LadyFern/Herbs) считает great_forest_flora.py — вся логика мест там.
import unreal

GRAPH = '/Game/Polyana/PCG/PCG_GF_Cover'
CHANNELS = ['Grass', 'Mud', 'Moss', 'Path', 'Bilberry', 'Bracken', 'LadyFern', 'Herbs']
POINTS_PER_M2 = 4.0
WIND_TP = '/ProceduralVegetationEditor/SampleAssets/Materials/GlobalFoliageActor/Wind_TransformProvider.Wind_TransformProvider'
MP = '/Game/Megaplant_Library'
LF = '/Game/Fab/Megascans/Plants/Lady_Fern_wdvlditia/High/wdvlditia_tier_1/StaticMeshes/SM_wdvlditia_Var'
CL = '/Game/Fab/Megascans/Plants/Clover_Varieties_rbpof/High/rbpof_tier_1/StaticMeshes/SM_rbpof_Var'

PLANTS = [
    dict(name='Bilberry', kind='skinned', seed=101, scale=(0.8, 1.3), sink=2.0,
         meshes=[f'{MP}/Plant_Bilberry/Plant_Bilberry_01/Plant_Bilberry_01_{v}' for v in 'ABCD']),
    dict(name='Bracken', kind='skinned', seed=202, scale=(0.75, 1.2), sink=3.0, prune=80.0,
         meshes=[f'{MP}/Plant_Bracken_Fern/Plant_Bracken_Fern_01/Plant_Bracken_Fern_01_{v}' for v in 'ABCD']),
    dict(name='LadyFern', kind='static', seed=303, scale=(0.8, 1.25), sink=3.0, prune=45.0,
         meshes=[f'{LF}{v}' for v in 'ABCDEFGHI']),
    dict(name='Herbs', kind='static', seed=404, scale=(0.7, 1.2), sink=0.5,
         meshes=[f'{CL}{v}' for v in 'ABC']),
]


def _sel(name):
    # set_point_property/set_attribute_name из Python не сохраняются в структуре — только import_text
    s = unreal.PCGAttributePropertyInputSelector()
    s.import_text(f'PCGBegin({name})PCGEnd')
    return s


def _out_sel(name):
    s = unreal.PCGAttributePropertyOutputSelector()
    s.import_text(f'PCGBegin({name})PCGEnd')
    return s


def _thr_const(v):
    t = unreal.PCGAttributeFilterThresholdSettings()
    t.set_editor_property('use_constant_threshold', True)
    at = t.get_editor_property('attribute_types')
    at.set_editor_property('type', unreal.PCGMetadataTypes.DOUBLE)
    at.set_editor_property('double_value', float(v))
    t.set_editor_property('attribute_types', at)
    t.set_editor_property('inclusive', True)
    return t


def _thr_attr(name, inclusive=True):
    t = unreal.PCGAttributeFilterThresholdSettings()
    t.set_editor_property('use_constant_threshold', False)
    t.set_editor_property('use_spatial_query', False)
    t.set_editor_property('threshold_attribute', _sel(name))
    t.set_editor_property('inclusive', inclusive)
    return t


class B:
    def __init__(self, g):
        self.g = g; self.x = 0

    def add(self, cls, x, y, **props):
        n, s = self.g.add_node_of_type(cls)
        for k, v in props.items():
            s.set_editor_property(k, v)
        n.set_node_position(x, y) if hasattr(n, 'set_node_position') else None
        return n, s

    def link(self, a, ap, b, bp):
        self.g.add_edge(a, ap, b, bp)


def _noise(b, x, y, target, seed, lo=0.0, hi=1.0):
    n, s = b.add(unreal.PCGAttributeNoiseSettings, x, y, mode=unreal.PCGAttributeNoiseMode.SET,
                 noise_min=lo, noise_max=hi, clamp_result=False)
    s.set_editor_property('input_source', _sel('$Density'))
    s.set_editor_property('output_target', _out_sel(target))
    s.set_editor_property('seed', seed)
    return n


def _range(b, x, y, target, lo, hi):
    n, s = b.add(unreal.PCGAttributeFilteringRangeSettings, x, y)
    s.set_editor_property('target_attribute', _sel(target))
    s.set_editor_property('min_threshold', lo); s.set_editor_property('max_threshold', hi)
    return n


def _skinned_spawner(b, x, y, mesh):
    # спавнер обтянутых сеток берёт меш только из атрибута (строка/путь); шаблон — как в примере Epic с ветром
    ex = unreal.load_asset('/ProceduralVegetationEditor/SampleAssets/PCG/Wind_Example_PCG')
    sp_ex = [n for n in ex.nodes if isinstance(n.get_settings(), unreal.PCGSkinnedMeshSpawnerSettings)][0].get_settings()
    td_text = sp_ex.get_editor_property('mesh_selector_parameters').get_editor_property('template_descriptor').export_text()
    an, as_ = b.add(unreal.PCGAddAttributeSettings, x, y)
    at = as_.get_editor_property('attribute_types')
    at.set_editor_property('type', unreal.PCGMetadataTypes.SOFT_OBJECT_PATH)
    obj = unreal.load_asset(mesh)
    sop = unreal.SoftObjectPath(); sop.import_text(obj.get_path_name())
    at.set_editor_property('soft_object_path_value', sop)
    as_.set_editor_property('attribute_types', at)
    as_.set_editor_property('output_target', _out_sel('MeshPath'))
    n, s = b.add(unreal.PCGSkinnedMeshSpawnerSettings, x + 300, y)
    ms = s.get_editor_property('mesh_selector_parameters')
    td = unreal.PCGSoftSkinnedMeshComponentDescriptor()
    td.import_text(td_text)
    ms.set_editor_property('template_descriptor', td)
    ms.set_editor_property('mesh_attribute', _sel('MeshPath'))
    b.link(an, 'Out', n, 'In')
    return an


def _static_spawner(b, x, y, meshes):
    n, s = b.add(unreal.PCGStaticMeshSpawnerSettings, x, y)
    s.set_mesh_selector_type(unreal.PCGMeshSelectorWeighted)
    ms = s.get_editor_property('mesh_selector_parameters')
    entries = []
    for m in meshes:
        e = unreal.PCGMeshSelectorWeightedEntry()
        d = e.get_editor_property('descriptor')
        d.set_editor_property('static_mesh', unreal.load_asset(m))
        e.set_editor_property('descriptor', d); e.set_editor_property('weight', 1)
        entries.append(e)
    ms.set_editor_property('mesh_entries', entries)
    return n


def build(path=GRAPH):
    lib = unreal.EditorAssetLibrary
    if lib.does_asset_exist(path):            # граф уже назначен области — чистим узлы, а не удаляем ресурс
        g = unreal.load_asset(path)
        for n in list(g.nodes):
            g.remove_node(n)
    else:
        pkg, name = path.rsplit('/', 1)
        g = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, pkg, unreal.PCGGraph, unreal.PCGGraphFactory())
    b = B(g)
    q, qs = b.add(unreal.PCGQuerySettings, 0, 0)
    qp = qs.get_editor_property('query_params')
    qp.set_editor_property('channels', CHANNELS)
    qp.set_editor_property('query_type', unreal.PCGQueryType.FINAL)
    qp.set_editor_property('get_impact_normal', True)
    qs.set_editor_property('query_params', qp)
    smp, _ = b.add(unreal.PCGSurfaceSamplerSettings, 300, 0, points_per_squared_meter=POINTS_PER_M2,
                   point_extents=unreal.Vector(5, 5, 5), looseness=1.0)
    b.link(q, 'Out', smp, 'Surface')
    report = []
    for row, p in enumerate(PLANTS):
        y = row * 500
        nz = _noise(b, 600, y, '$Density', p['seed'])
        b.link(smp, 'Out', nz, 'In')
        f = _range(b, 900, y, p['name'], _thr_attr('$Density'), _thr_const(10.0))
        b.link(nz, 'Out', f, 'In')
        tr, _ = b.add(unreal.PCGTransformPointsSettings, 1200, y,
                      rotation_min=unreal.Rotator(0, 0, 0), rotation_max=unreal.Rotator(0, 360, 0),
                      scale_min=unreal.Vector(p['scale'][0], p['scale'][0], p['scale'][0]),
                      scale_max=unreal.Vector(p['scale'][1], p['scale'][1], p['scale'][1]), uniform_scale=True,
                      offset_min=unreal.Vector(0, 0, -p['sink']), offset_max=unreal.Vector(0, 0, -p['sink'] * 0.3))
        b.link(f, 'InsideFilter', tr, 'In')
        last = tr
        if p.get('prune'):
            r = p['prune']
            bm, _ = b.add(unreal.PCGBoundsModifierSettings, 1500, y, mode=unreal.PCGBoundsModifierMode.SET,
                          bounds_min=unreal.Vector(-r, -r, -10), bounds_max=unreal.Vector(r, r, 10))
            b.link(last, 'Out', bm, 'In')
            pr, ps = b.add(unreal.PCGSelfPruningSettings, 1800, y)
            pp = ps.get_editor_property('parameters')
            pp.set_editor_property('pruning_type', unreal.PCGSelfPruningType.ALL_EQUAL)
            pp.set_editor_property('randomized_pruning', True)
            ps.set_editor_property('parameters', pp)
            b.link(bm, 'Out', pr, 'In')
            last = pr
        if p['kind'] == 'static':
            sp = _static_spawner(b, 2100, y, p['meshes'])
            b.link(last, 'Out', sp, 'In')
        else:
            vn = _noise(b, 2100, y, 'Var', p['seed'] + 7)
            b.link(last, 'Out', vn, 'In')
            k = len(p['meshes'])
            for i, m in enumerate(p['meshes']):
                lo = _thr_const(i / k); hi = _thr_const((i + 1) / k); hi.set_editor_property('inclusive', i == k - 1)
                vf = _range(b, 2400, y + i * 110, 'Var', lo, hi)
                b.link(vn, 'Out', vf, 'In')
                sp = _skinned_spawner(b, 2700, y + i * 110, m)   # вход — узел атрибута
                b.link(vf, 'InsideFilter', sp, 'In')
        report.append(p['name'])
    lib.save_loaded_asset(g, False)
    print('GF_COVER_GRAPH', path, report, len(g.nodes), 'nodes')
    return g
