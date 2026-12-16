import time, os, json, subprocess as sp, sys
from launch import w, src, dst, project, b, engine
import control

sys.path.insert(0, str(b))
from client import Client

control.forest.PROJECT = project.as_posix()
control.forest.MAP = "/Game/Tests/L_Anna_C1.L_Anna_C1"
stage = sys.argv[1]
assert stage.isalnum()
r = w / stage
control.work = r
pid = int((r / "pid").read_text())


def py(s):
    pre = f"""import time,traceback,math
base="/Game/BenchAnna"
def guard(names):
    runpy.run_path(str(Path.home()/".codex/skills/unreal-editor-automation/scripts/guard.py"))["require_copy"]("{(src / project.name).as_posix()}",str(project),"5.9",base,[base+"/"+n for n in names])
def anna(world):
    actor,=[a for a in u.GameplayStatics.get_all_actors_of_class(world,u.Actor) if "BP_MHC_Anna_C1_Full" in a.get_name()]
    comps={{c.get_name():c for c in actor.get_components_by_class(u.SkeletalMeshComponent)}}
    return actor,comps["Body"],comps["Face"]
guard(["ABP_Gait"])
"""
    return control.run(pre + s)


def clients():
    print(
        py(
            'world=ed.get_game_world() or editor()\nassert world.get_path_name() in ("/Game/Tests/L_Anna_C1.L_Anna_C1","/Game/Tests/UEDPIE_0_L_Anna_C1.L_Anna_C1")\n[world.get_path_name(),dirty()]'
        )
    )
    pw = dst / "Saved/PinWright"
    port = int((pw / "gateway-port").read_text())
    lines = (
        sp.check_output(
            ["netstat", "-ano", "-p", "tcp"], creationflags=sp.CREATE_NO_WINDOW
        )
        .decode(errors="replace")
        .splitlines()
    )
    for n in (8000, port, 8323):
        owners = {
            int(a[-1])
            for a in map(str.split, lines)
            if len(a) == 5 and a[1].endswith(":" + str(n)) and a[2].endswith(":0")
        }
        assert owners == {pid}, (n, owners)
    return Client(
        "PinWright", port, (pw / "gateway-token").read_text().strip()
    ), Client("KismetAI", 8323, (engine / ".kismet/mcp_token").read_text().strip())


def pin(c, what, **kw):
    reply = c.call("call", method=what, args=kw)
    print(what, reply[:500], flush=True)
    obj = json.loads(reply)
    if "error" in obj or obj.get("success") == False:
        raise RuntimeError(str(obj)[:400])
    return obj


if __name__ == "__main__":
    print(
        py(
            "".join(
                (w / f).read_text(encoding="utf-8-sig") + "\n" for f in sys.argv[2:]
            )
            + sys.stdin.read()
        )
    )
