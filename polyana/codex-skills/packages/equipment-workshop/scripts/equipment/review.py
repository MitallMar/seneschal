"""Fresh Godot GLTFDocument check and optional off-screen images with locked cameras."""

import json
import subprocess
from pathlib import Path

from .common import HERE, SUFFIXES, fresh, read, require, save, sha
from .delivery import verify

GODOT = Path("C:/Polyana/Dolya/qa/Workshop01/runtime/Godot_v4.8-stable_win64_console.exe")
PROJECT = """config_version=5
[application]
config/name="Equipment Workshop"
[rendering]
renderer/rendering_method="gl_compatibility"
anti_aliasing/quality/msaa_3d=2
"""


def stage(source, out, *, catalog, engine=GODOT, capture=False, clip="Bend", frame=60, field=None):
    report = verify(source)
    require(report.get("finished"), "use --finish before stage")
    selected = report.get("selected", "")
    require(selected in ("", "item", "retry"), "unexpected fit selection")
    require((engine.parent / "_sc_").is_file(), "use the portable Godot build with _sc_")
    cmd = [engine, "--audio-driver", "Dummy"]
    require(
        subprocess.check_output([*cmd, "--version"], timeout=20).startswith(b"4.8."),
        "use Godot 4.8",
    )
    folder = fresh(out).resolve()

    def take(name, target):
        f = source / selected / name
        expected = report["files"][f.relative_to(source).as_posix()]
        require(sha(f) == expected, "input changed")
        (folder / target).write_bytes(f.read_bytes())
        require(sha(folder / target) == expected, "bad copy")

    take("recipe.json", "recipe.json")
    recipe = read(folder / "recipe.json")
    for s in SUFFIXES:
        for finish in ("steel", "special"):
            key = finish + s + ".glb"
            take("coat/" + key, key)
    actor = report.get("body")
    size, center = (0.36, 0.135) if actor else (0.84, 0.23)
    if actor:
        from .rig import Body

        c = catalog()
        for key, dest in [("glb", "body.glb"), ("bind", "bind.json")]:
            c.copy(actor, key, folder / dest)
            pinned = report["inputs"].get(actor + "/" + key)
            if pinned:
                require(sha(folder / dest) == pinned, "changed rig " + key)
        body = Body(folder)
        require(
            clip in body.g.clips and 0 <= frame <= round(body.g.duration(clip) * 60),
            "clip or frame outside Rig01",
        )
    else:
        require(clip == "Bend" and frame == 60, "clip and frame require a fitted bracer")
    request = {
        "body": bool(actor),
        "capture": capture,
        "clip": clip,
        "frame": frame,
        "center": center,
        "size": field or size,
        "kit": "groups" in report,
        "frame_kit": "groups" in report and field is None,
    }
    save(folder / "request.json", request)
    (folder / "project.godot").write_text(PROJECT, encoding="utf-8")
    (folder / "inspect.gd").write_bytes((HERE / "inspect.gd").read_bytes())
    display = (
        ["--windowed", "--position", "-32000,-32000", "--resolution", "1280x800", "--disable-vsync"]
        if capture
        else ["--headless"]
    )
    with (folder / "godot.log").open("xb") as file:
        run = subprocess.run(
            [
                *cmd,
                *display,
                "--path",
                folder,
                "--script",
                "res://inspect.gd",
                "--quit-after",
                "600",
            ],
            stdout=file,
            stderr=subprocess.STDOUT,
            timeout=180,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    log = (folder / "godot.log").read_text("utf8", errors="replace")
    require(
        run.returncode == 0 and "WORKSHOP_GODOT_OK" in log and "ERROR:" not in log,
        "Godot check failed: " + str(folder / "godot.log") + "\n" + log[-650:],
    )
    result = read(folder / "observations.json")
    shots = result["views"]
    checks = result["checks"]
    require(len(shots) == (19 if actor else 5), "missing views")
    require(
        checks["triangles"]
        == {
            name + s: recipe["checks"]["raw" + s]["triangles"]
            for name in ("steel", "special")
            for s in SUFFIXES
        },
        "GLB triangle count mismatch",
    )
    record = {
        "views": len(shots),
        "capture": capture,
        "engine": result["version"],
        "source": sha(source / "report.json"),
    }
    pairs = [("detail", "neutral"), ("detail", "special"), ("detail", "lod")]
    if actor:
        import numpy as np

        require(
            set(checks["clips"]) == set(body.g.clips)
            and all(abs(checks["clips"][k] - body.g.duration(k)) < 0.001 for k in body.g.clips),
            "Godot clip mismatch",
        )
        pose = body.g.pose(clip, [frame / 60])[0] @ body.ibm
        errors = []
        for tag in (".R", ".L"):
            x, y, z = body.frame(tag, pose)[:3, 3]
            errors.append(
                np.linalg.norm(np.array([x, z, -y]) - 1000 * np.array(checks["mounts"][tag]))
            )
        record["mount_error_mm"] = float(max(errors))
        require(max(errors) < 0.1, "mount drift " + str(errors))
        pairs.extend((k, k + "_off") for k in ("body", "left", "right", "field16", "field32"))
        pairs.extend((k, k + s) for k in ("left", "right") for s in ("_neutral", "_inside"))
    for left, right in pairs:
        require(
            all(shots[left][k] == shots[right][k] for k in ("size", "transform")), "camera drift"
        )
    if capture:
        from PIL import Image, ImageChops

        from .compare import changed_pixels

        record["changed_pixels"] = {}
        for name in shots:
            with Image.open(folder / (name + ".png")) as im:
                require(
                    im.size == (1280, 800)
                    and any(a != b for a, b in im.convert("RGB").getextrema()),
                    "empty or wrongly sized image " + name,
                )
        for left, right in pairs:
            with (
                Image.open(folder / (left + ".png")) as a,
                Image.open(folder / (right + ".png")) as b,
            ):
                delta = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
                changed = changed_pixels(delta, 12)
                record["changed_pixels"][right] = changed
                if right.endswith("_off") and not right.startswith("field"):
                    require(changed > 0, "item invisible in " + left)
        album = {
            "item": report.get("item", "Сборка из деталей"),
            "body": actor,
            "clip": clip,
            "frame": frame,
            "views": shots,
        }
        (folder / "views.js").write_text(
            "const data=" + json.dumps(album, allow_nan=False) + ";\n", encoding="utf-8"
        )
        (folder / "index.html").write_bytes((HERE / "gallery.html").read_bytes())
    save(folder / "review.json", record)
    return record
