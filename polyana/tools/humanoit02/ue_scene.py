"""UE 5.9, use only through ue_probe.py with its project, map and PID checks."""
import unreal as u
import json, struct
from pathlib import Path
out=lab/'logs'
base='/Game/Townsfolk'

def get(obj,key):return obj.get_editor_property(key)
def props(obj,**kv):
    for k,v in kv.items(): obj.set_editor_property(k,v)
    return obj
def exact(o,name):
    assert o and o.get_path_name()==name+'.'+name.rsplit('/',1)[1],str(o)
    return o
def load(name):return exact(u.load_asset(name),name)
def save(o,name):
    exact(o,name)
    assert name.startswith(base+'/') and u.EditorAssetLibrary.save_loaded_asset(o,False)
def record(obj):
    s=json.dumps(obj,indent=2,ensure_ascii=False)
    (out/f'{run}_{job}.json').write_text(s,encoding='utf8')
    print('HUMANOIT',s[:350])
residents=json.loads(Path(__file__).with_name('residents.json').read_text(encoding='utf8'))
cases=[p['id'] for p in residents]
def supported(path):
    assert path.startswith(base+'/') and '..' not in path
    return path
def paths(case):
    assert case in cases
    files=json.loads((out/f'{case}-objects.json').read_text())
    assert files and all(v.startswith(base+'/'+case+'/') for v in files)
    return files
def mesh(case):
    p,=[v for v in paths(case) if v.endswith('/SkeletalMeshes/'+case)]
    return load(supported(p))
def check_scope(names):
    import runpy
    return runpy.run_path(str(Path.home()/'.codex/skills/unreal-editor-automation/scripts/guard.py'))['require_copy'](lab.parent/'Anna_C1/UE59_FigureW/AnnaC1.uproject',lab/'UE59/AnnaC1.uproject','5.9',base,names)
def dispatch(file):
    fp=Path(__file__).with_name(file)
    exec(compile(fp.read_text(encoding='utf8'),str(fp),'exec'),globals())
if job=='ground':dispatch('stage.py')
elif job=='check':record(dict(engine=u.SystemLibrary.get_engine_version(),project=u.Paths.project_dir(),stage=base))
elif job=='release':u.SystemLibrary.quit_editor()
elif job.startswith(('import_','audit_')):dispatch('ue_glb.py')
elif job in ['parents','support','trim','fixtrim','verify']:dispatch('materials.py')
elif job in ['group','pilot','overview','motion']:dispatch('group_ue.py')
elif job in ['scene','show']:dispatch('lineup.py')
else:raise ValueError(job)
