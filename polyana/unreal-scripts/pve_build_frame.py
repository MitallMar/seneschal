# Builds the frame of a PVE graph made from the Epic sample PVE_Sample_Plant_01:
#  - adds 'Extract From Mesh' and plugs it into the Mesh Builder instead of the Grower chain;
#  - adds a third Foliage Distributor + Palette (basal rosette) between the leaf distributor and Export.
# Node settings are filled later by Claude through MCP. Result -> Saved/Scripts/pve_build_frame_out.txt
import unreal, os, traceback

ASSET = '/Game/Polyana/Flora/Romashka/PVE/PVE_Romashka_Auto'
OUT = os.path.join(unreal.Paths.project_saved_dir(), 'Scripts', 'pve_build_frame_out.txt')
lines = []
def log(*a):
    lines.append(' '.join(str(x) for x in a))

def find_node(nodes, prefix):
    for n in nodes:
        if n.get_name().startswith(prefix):
            return n
    raise RuntimeError('node not found: ' + prefix)

def add(g, cls, x, y, title):
    res = g.add_node_of_type(cls)
    node = res[0] if isinstance(res, (tuple, list)) else res
    for k, v in (('position_x', x), ('position_y', y)):
        try:
            node.set_editor_property(k, v)
        except Exception as e:
            log('  pos', k, 'ERR', e)
    try:
        node.set_editor_property('node_title', title)
    except Exception as e:
        log('  title ERR', e)
    log('added', node.get_name(), title)
    return node

try:
    asset = unreal.load_asset(ASSET)
    g = [x for x in unreal.ObjectIterator(unreal.PCGGraph) if x.get_path_name().startswith(ASSET + '.')][0]
    nodes = [x for x in unreal.ObjectIterator(unreal.PCGNode) if x.get_path_name().startswith(g.get_path_name() + '.')]
    names = [n.get_name() for n in nodes]
    log('graph', g.get_path_name(), 'nodes', names)
    if any(n.startswith('ProceduralVegetationExtractFromMesh') for n in names):
        log('frame already built, nothing to do')
    else:
        mesher = find_node(nodes, 'ProceduralVegetationMesher')
        slope = find_node(nodes, 'ProceduralVegetationSlope')
        leafdist = find_node(nodes, 'ProceduralVegetationFoliageDistributor_2')
        export = find_node(nodes, 'Export')

        extract = add(g, unreal.PVExtractFromMeshSettings, -400, -400, 'Extract Romashka')
        log('remove slope->mesher', g.remove_edge(slope, 'Out', mesher, 'In'))
        log('add extract->mesher', g.add_edge(extract, 'Out', mesher, 'In'))

        rosette = add(g, unreal.PVFoliageDistributorSettings, 1060, -192, 'Rosette')
        rpal = add(g, unreal.PVFoliagePaletteSettings, 900, 0, 'Rosette Palette')
        log('remove leafdist->export', g.remove_edge(leafdist, 'Out', export, 'In'))
        log('add leafdist->rosette', g.add_edge(leafdist, 'Out', rosette, 'In'))
        log('add rpal->rosette', g.add_edge(rpal, 'Out', rosette, 'Foliage'))
        log('add rosette->export', g.add_edge(rosette, 'Out', export, 'In'))
        try:
            g.force_notification_for_editor()
        except Exception as e:
            log('notify ERR', e)
        asset.modify()
        log('saved', unreal.EditorAssetLibrary.save_asset(ASSET, only_if_is_dirty=False))
    nodes = [x for x in unreal.ObjectIterator(unreal.PCGNode) if x.get_path_name().startswith(g.get_path_name() + '.')]
    log('final nodes', [n.get_name() for n in nodes])
except Exception:
    log('FATAL', traceback.format_exc())

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))
unreal.log('PVE frame script done: ' + OUT)
