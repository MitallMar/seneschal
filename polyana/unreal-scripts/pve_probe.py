# Read-only probe of the PVE graph of the romashka. Changes nothing.
import unreal, os, traceback

OUT = os.path.join(unreal.Paths.project_saved_dir(), 'Scripts', 'pve_probe_out.txt')
lines = []
def log(*a):
    lines.append(' '.join(str(x) for x in a))

def safe(label, fn):
    try:
        v = fn()
        log(label, '=>', v)
        return v
    except Exception as e:
        log(label, 'ERR', type(e).__name__, str(e)[:200])
        return None

ASSET = '/Game/Polyana/Flora/Romashka/PVE/PVE_Romashka'
try:
    asset = unreal.load_asset(ASSET)
    log('asset', asset.get_path_name(), asset.get_class().get_name())
    log('asset dir', [d for d in dir(asset) if not d.startswith('_')])
    for p in ['graph', 'pv_graph', 'graph_instance', 'procedural_vegetation_graph', 'editor_graph']:
        safe('prop ' + p, lambda p=p: asset.get_editor_property(p))

    log('--- unreal names with PV / ProceduralVeget / DynamicWind ---')
    log([n for n in dir(unreal) if n.startswith('PV') or 'ProceduralVeget' in n or 'DynamicWind' in n])

    log('--- PCG graphs inside the asset ---')
    graphs = [g for g in unreal.ObjectIterator(unreal.PCGGraph) if ASSET in g.get_path_name()]
    for g in graphs:
        log('graph', g.get_path_name(), g.get_class().get_name())
    log('--- PCG nodes inside the asset ---')
    nodes = [n for n in unreal.ObjectIterator(unreal.PCGNode) if ASSET in n.get_path_name()]
    log('node count', len(nodes))
    for n in nodes:
        s = None
        for getter in (lambda: n.get_settings(), lambda: n.get_editor_property('settings_interface')):
            try:
                s = getter()
                if s: break
            except Exception:
                pass
        title = ''
        try:
            title = n.get_editor_property('node_title')
        except Exception:
            pass
        log('node', n.get_name(), '| title:', title, '| settings:', s.get_class().get_name() if s else None)
        if s:
            cls = s.get_class().get_name()
            for p in ['params', 'foliage_infos', 'export_settings', 'mode', 'parametric_settings']:
                try:
                    v = s.get_editor_property(p)
                    log('    ', p, '=', str(v)[:300])
                except Exception:
                    pass
    if graphs:
        g = graphs[0]
        log('graph dir', [d for d in dir(g) if not d.startswith('_')])
except Exception:
    log('FATAL', traceback.format_exc())

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))
unreal.log('PVE probe written: ' + OUT)
