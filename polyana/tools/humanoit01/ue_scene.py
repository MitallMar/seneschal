"""UE 5.9, use only through ue_probe.py with its project, map and PID checks."""
import unreal as u
import json, struct
from pathlib import Path
out=lab/'logs'
base='/Game/Humanoit'
mp='/Game/MetaHumans/MHC_Anna_C1_Full/Face/SKM_MHC_Anna_C1_Full_FaceMesh'
def get(obj,key):return obj.get_editor_property(key)
def props(obj,**kv):
    for k,v in kv.items(): obj.set_editor_property(k,v)
    return obj
def exact(o,name):
    assert o and o.get_path_name()==name+'.'+name.rsplit('/',1)[1],str(o)
    return o
def load(name):return exact(u.load_asset(name),name)
def record(obj):
    s=json.dumps(obj,indent=2,ensure_ascii=False)
    (out/f'{run}_{job}.json').write_text(s,encoding='utf8')
    print('HUMANOIT',s[:350])
def inspect_groom(g):
    return [[get(x,k) for k in ('num_curves','num_guides')] for x in get(g,'hair_groups_info')]
def bindinfo(b):
    return [[get(x,k) for k in ('ren_root_count','sim_root_count','ren_lod_count','sim_lod_count')] for x in get(b,'group_infos')]
style='CinderV3'
def pair():
    g=load(base+'/'+style); b=load(base+'/Bind'+style)
    assert get(b,'groom')==g and get(b,'target_skeletal_mesh')==load(mp)
    assert inspect_groom(g)==[[12000,480]]
    assert bindinfo(b)==[[12000,480,8,8]],bindinfo(b)
    return g,b
if job=='verify_v3':
    bg=load(base+'/Bind'+style)
    remaining=iter(range(1200))
    def wait_binding(dt):
        if not bindinfo(bg) and next(remaining,None) is not None:return
        u.unregister_slate_post_tick_callback(bh)
        g,b=pair()
        record({'fitted':inspect_groom(g),'bind':bindinfo(b),'mat':get(g,'hair_groups_materials')[0].export_text()})
    bh=u.register_slate_post_tick_callback(wait_binding)
if job=='release':
    u.SystemLibrary.quit_editor()
if job=='render_v3':
    fp=Path(__file__).with_name('play.py')
    exec(compile(fp.read_text(encoding='utf8'),str(fp),'exec'),globals())
