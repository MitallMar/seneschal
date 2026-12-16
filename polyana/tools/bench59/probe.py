import unreal as u, os, json, time
from pathlib import Path
p=Path(u.Paths.get_project_file_path()).resolve()
v=u.SystemLibrary.get_engine_version()
if not p.samefile(os.environ["BENCH_PROJECT"]) or not v.startswith("5.9."): raise RuntimeError("wrong instance")
out={}
if p.stem=="Polyana":
    root="/Game/Fab/Megascans/Plants/Swamp_Grass_tefocd1r/High/tefocd1r_tier_1/StaticMeshes"
    for x in "ABCDEFGH":
        name=root+"/SM_tefocd1r_Var"+x
        mesh=u.EditorAssetLibrary.load_asset(name)
        if mesh.get_path_name().split(".")[0]!=name: raise RuntimeError(name)
        ns=mesh.get_editor_property("nanite_settings")
        out[x]=[ns.get_editor_property("enabled"),str(ns.get_editor_property("shape_preservation"))]
        u.log("BENCH_MESH "+x+" "+str(out[x]))
elif p.stem=="SeneschalLab":
    import runpy
    os.environ.update(SENESCHAL_LAB_RUN="5dad9d80a0a0",SENESCHAL_LAB_MODE="reopen")
    graph=runpy.run_path(str(p.parents[1]/"check_pcgex.py"))["graph"]
    out["classes"]=[a for a in dir(u) if a.startswith("PCG") and ("Test" in a or "Library" in a or "Execut" in a) and not a.startswith("PCGEx")]
    for obj in [graph,u.PCGComponent,u.PCGCreatePointsSettings]:
        u.log("API "+str([x for x in dir(obj) if any(k in x for k in ("execut","generat","point","graph","output"))]))
else: raise RuntimeError(p)
u.log("BENCH_OK "+os.environ["BENCH_ID"]+" "+v+" "+json.dumps(out))
