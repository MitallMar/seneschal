import unreal as u,os,runpy,json,time,traceback
from pathlib import Path
p=Path(u.Paths.get_project_file_path()).resolve()
if not p.samefile(Path(__file__).resolve().parents[1]/"Seneschal/lab/SeneschalLab.uproject") or not u.SystemLibrary.get_engine_version().startswith("5.9."): raise RuntimeError("wrong lab")
os.environ.update(SENESCHAL_LAB_RUN="5dad9d80a0a0",SENESCHAL_LAB_MODE="reopen")
ctx=runpy.run_path(str(p.parents[1]/"check_pcgex.py"))
graph=ctx["graph"]
pcg=u.get_editor_subsystem(u.PCGEditorSubsystem)
nodes=ctx["chain"]
settings=nodes[0].get_settings()
pts=[]
for i in range(5):
    pt=u.PCGPoint()
    pt.set_editor_property("transform",u.Transform(location=[10*i,0,0]))
    pts.append(pt)
settings.set_editor_property("points_to_create",pts)
inst=pcg.spawn_graph_instance(graph,"BenchPoints",u.Transform())
source=inst.actor.get_component_by_class(u.PCGComponent)
def read():
    return [json.loads(pcg.get_node_data_view(source,node,"Out","LabIndex",0,5)) for node in nodes[1:3]]
u.log("BENCH_ARM "+str(read()))
start=time.monotonic()
job=None
def tick(dt):
    global job
    try:
        if time.monotonic()-start>60:raise TimeoutError()
        if job is None:
            if time.monotonic()-start<3:return
            job=pcg.execute_graph_instance(source)
            return
        if not job.is_complete:return
        data=read()
        if "pending" in str(data):return
        u.log("BENCH_VIEW "+json.dumps(data))
    except Exception:
        u.log_error(traceback.format_exc())
    u.unregister_slate_post_tick_callback(handle)
handle=u.register_slate_post_tick_callback(tick)
