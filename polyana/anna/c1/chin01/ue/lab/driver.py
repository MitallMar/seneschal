import unreal as u, runpy, math, sys, traceback, re, json
from pathlib import Path

w = Path("C:/Polyana/00/03_Codex/Anna_Chin/01UE/lab")
base = w.parents[2] / "Anna_C1"
cmd = u.SystemLibrary.get_command_line()
run = re.search(r"-AnnaChin=(\w+)", cmd)[1]
out = w / run
assert "-RenderOffscreen" in cmd and "-unattended" in cmd and out.is_dir()
prefix = "/Game/Anna/HairE"
bp = "/Game/MetaHumans/MHC_Anna_C1_Full/BP_MHC_Anna_C1_Full"
mp = "/Game/MetaHumans/MHC_Anna_C1_Full/Face/SKM_MHC_Anna_C1_Full_FaceMesh"
colors = ["Chestnut", "Pearl", "Honey", "Gold", "Violet"]


def guard(pre, paths):
    print(
        "CHIN",
        run,
        runpy.run_path(
            str(Path.home() / ".codex/skills/unreal-editor-automation/scripts/guard.py")
        )["require_copy"](
            base / "UE59_Hair12D/AnnaC1.uproject",
            base / "UE59_ChinLab/AnnaC1.uproject",
            "5.9",
            pre,
            paths,
        ),
    )


guard(prefix, [prefix + "/" + n for n in ["Anna12D", "Bind12D"]])


def load(p):
    x = u.load_asset(p)
    assert x and x.get_path_name() == p + "." + p.split("/")[-1], p
    return x


def verify12(g, bind):
    def get(x, k):
        return x.get_editor_property(k)

    old = load(prefix + "/AnnaFringe")
    for key in [
        "hair_groups_materials",
        "hair_groups_rendering",
        "hair_groups_interpolation",
        "hair_groups_physics",
        "hair_groups_lod",
    ]:
        assert [v.export_text() for v in get(old, key)] == [v.export_text() for v in get(g, key)], (
            key
        )
    curves = [72032, 4094, 600, 3384, 2900]
    guides = [2305, 163, 48, 270, 116]
    groups = get(g, "hair_groups_info")
    rows = [[get(x, k) for k in ("num_curves", "num_guides")] for x in groups]
    print("CHIN groups", rows)
    assert rows == [list(x) for x in zip(curves, guides)]
    assert get(bind, "groom") == g and get(bind, "target_skeletal_mesh") == load(mp)
    info = [
        [get(x, k) for k in ("ren_root_count", "sim_root_count", "ren_lod_count", "sim_lod_count")]
        for x in get(bind, "group_infos")
    ]
    print("CHIN bind verified", info)
    assert info == [r + [8, 8] for r in rows]
    print("CHIN rendering", [v.export_text() for v in get(g, "hair_groups_rendering")])


def go():
    guard(mp.rsplit("/", 1)[0], [mp, mp.rsplit("/", 1)[0] + "/ABP_Anna_Trait"])
    guard("/Game/MetaHumans/Common/Face", ["/Game/MetaHumans/Common/Face/Face_Archetype_Skeleton"])
    guard("/Game/Anna/Lips", ["/Game/Anna/Lips/Gaze_Anim", "/Game/Anna/Lips/Stress"])
    yield
    exec(compile((out / "task.py").read_text(encoding="utf-8-sig"), "task.py", "exec"), globals())
    yield from task()
    print("CHIN DONE", run)


work = go()


def tick(dt):
    try:
        next(work)
        return
    except StopIteration:
        pass
    except Exception:
        u.log_error(traceback.format_exc())
    u.unregister_slate_post_tick_callback(handle)
    u.SystemLibrary.quit_editor()


handle = u.register_slate_post_tick_callback(tick)
