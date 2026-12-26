"""Run a private Godot project. Never import in the source directory."""
from pathlib import Path
import os
import re
import csv
import shutil
import subprocess
import time

HERE = Path(__file__).parent


def engine(exe, out, tag, args, marker=None):
    if not (exe.parent / "_sc_").is_file() or not exe.is_file():
        raise ValueError("Укажите отдельную переносную копию Godot с _sc_")
    env = dict(os.environ, TEMP=str(out / "tmp"), TMP=str(out / "tmp"))
    cmd = [str(exe), "--audio-driver", "Dummy", "--path", str(out / "stage"), *args]
    p = subprocess.run(cmd, capture_output=True, timeout=180, env=env, cwd=out,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    (out / (tag + ".out")).write_bytes(p.stdout)
    (out / (tag + ".err")).write_bytes(p.stderr)
    (out / (tag + ".exit")).write_text(str(p.returncode), encoding="ascii")
    log = p.stdout.decode("utf8", errors="replace")
    if (p.returncode or p.stderr.strip() or re.search(r"ERROR:|Parse Error|SCRIPT ERROR", log)
            or not log.startswith("Godot Engine v4.8.") or (marker and marker not in log.splitlines())):
        raise RuntimeError(f"Godot · {tag} · код {p.returncode} · см. {tag}.out, {tag}.err")
    return log.splitlines()[0]


def probe(exe, out, models):
    stage = out / "stage"
    for src in ("project.godot", "probe.gd"):
        shutil.copyfile(HERE / src, stage / src)
    version = engine(exe, out, "import", ["--headless", "--import"])
    changed = False
    for m in models:
        if not m.get("keep_keys"):
            continue
        file = stage / (m["id"] + ".glb.import")
        text = file.read_text(encoding="utf8")
        if text.count("_subresources={}") != 1:
            raise ValueError(f"{file.name} · неожиданная схема оптимизатора")
        file.write_text(text.replace("_subresources={}",
            '_subresources={\n"nodes": {\n"PATH:AnimationPlayer": {\n"optimizer/enabled": false\n}\n}\n}'),
            encoding="utf8")
        # Invalidate the fresh cache even on a filesystem with one-second mtimes.
        old = int(time.time()) - 60
        os.utime(file, (old, old))
        os.utime(stage / (m["id"] + ".glb"), (old, old))
        changed = True
    if changed:
        engine(exe, out, "preserve", ["--headless", "--import"])
    engine(exe, out, "inspect", ["--headless", "--script", "res://probe.gd", "--", out.as_posix()],
           "PROBE OK " + str(len(models)))
    return version


def shoot(exe, out, count):
    shutil.copyfile(HERE / "studio.gd", out / "stage/studio.gd")
    (out / "frames").mkdir()
    engine(exe, out, "shoot", ["--windowed", "--single-window", "--position", "-3800,-2400",
        "--resolution", "640x360", "--disable-vsync", "--script", "res://studio.gd", "--",
        out.as_posix()], "STUDIO OK " + str(count))


def shift26_roof(exe, out):
    """Run the original Shift26 clearance fixture against our selected imported F02."""
    src = HERE.parent / "shift26/00-stage/Etude"
    stage = out / "stage"
    for name in ("cast.json", "performer.gd"):
        shutil.copyfile(src / name, stage / name)
    gd = (src / "clearance.gd").read_text(encoding="utf8")
    if gd.count("res://animals/") != 1:
        raise ValueError("Изменился путь в архивной пробе прохода")
    (stage / "clearance.gd").write_text(gd.replace("res://animals/", "res://"), encoding="utf8")
    engine(exe, out, "roof", ["--headless", "--script", "res://clearance.gd", "--", out.as_posix(), "F02"])
    with (out / "skin.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    if [int(r["tick_120hz"]) for r in rows] != list(range(825)):
        raise ValueError("Неполная проверка движения под плитой")
    top, tick = max((float(r["roof_max_y"]), int(r["tick_120hz"])) for r in rows if r["roof_max_y"])
    margin = 1000 * (0.27 - top)
    match = re.search(r"QA F02 n=825 .*?clearance_mm=([\d.\-]+)", (out / "roof.out").read_text(encoding="utf8"))
    if not match or not 0 <= margin < 170 or abs(float(match[1]) - margin) > .01:
        raise ValueError("Расхождение независимого замера под плитой")
    return dict(model="F02", samples=len(rows), hz=120, tick=tick, height_mm=270, clearance_mm=margin)
