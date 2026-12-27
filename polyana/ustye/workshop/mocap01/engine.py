"""Stage only the test project. Isolated portable Godot 4.8, no editor or user preferences."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import datetime
import hashlib
import json

HERE = Path(__file__).parent.resolve()
PROFILE = "278fbcbfb3d922140a386332577ceaa10e403b021af0db2488a01d21e09490c6"
MODEL = "6dcc79179fbeaf5274946945c52d651ec7782ead66cfe169b24f5e663748b1e2"


def copy(src, dest, sha=None):
    if sha and hashlib.sha256(src.read_bytes()).hexdigest() != sha:
        raise ValueError(f"Wrong source: {src.name}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.read_bytes() == src.read_bytes():
        return
    shutil.copyfile(src, dest)


def stage(root, archive):
    project = root / "Stand"
    engine = root / "godot"
    if archive:
        for name in ["Godot_v4.8-stable_win64.exe", "Godot_v4.8-stable_win64_console.exe"]:
            copy(archive / "40-stage/godot" / name, engine / name)
        (engine / "_sc_").touch()
        copy(archive / "40-stage/Stand/Hound/Hound.glb.import", project / "Hound/Hound.glb.import", PROFILE)
        copy(root / "original/Hound.glb", project / "Hound/Hound.glb", MODEL)
        copy(
            root / "original/motion.json",
            project / "Hound/motion.json",
            "3ae622e0a8d1835ee03305f0d985c3a2a4220189d6524b563ba392bc226c201a",
        )
    for file in (HERE / "stand").rglob("*"):
        if file.suffix in (".gd", ".tscn", ".godot", ".gdshader", ".tres") and file.is_file():
            copy(file, project / file.relative_to(HERE / "stand"))
    return project


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base", type=Path)
    ap.add_argument("mode", choices=["import", "smoke", "head", "window", "stage"])
    ap.add_argument("test", nargs="?", default="inspect")
    ap.add_argument("args", nargs="*")
    ap.add_argument("--archive", type=Path)
    ap.add_argument("--size", default="1440x810")
    opts = ap.parse_args()
    root = opts.base.resolve()
    project = stage(root, opts.archive)
    if opts.mode == "stage":
        return
    assert (root / "godot/_sc_").exists() and (project / "project.godot").exists()
    assert opts.test.isidentifier()
    label = datetime.datetime.now().strftime("%m%d-%H%M%S-%f") + "-" + opts.mode + "-" + opts.test
    logs = root / "logs" / label
    logs.mkdir(parents=True)
    tmp = root / "tmp"
    tmp.mkdir(exist_ok=True)
    engine = root / "godot/Godot_v4.8-stable_win64_console.exe"
    argv = [
        str(engine),
        "--audio-driver",
        "Dummy",
        "--path",
        str(project),
        "--log-file",
        str(logs / "engine.log"),
    ]
    if opts.mode != "window":
        argv += ["--headless"]
    else:
        argv += [
            "--windowed",
            "--single-window",
            "--position",
            "-4000,-2400",
            "--resolution",
            opts.size,
            "--disable-vsync",
        ]
    if opts.mode == "import":
        argv += ["--import"]
    elif opts.mode == "smoke":
        argv += ["--quit-after", "12"]
    else:
        argv += ["--script", f"res://QA/{opts.test}.gd", "--", str(logs).replace("\\", "/"), *opts.args]
    print(logs, flush=True)
    env = {**os.environ, "TEMP": str(tmp), "TMP": str(tmp)}
    with (logs / "stdout.txt").open("wb") as out, (logs / "stderr.txt").open("wb") as err:
        r = subprocess.run(
            argv,
            stdout=out,
            stderr=err,
            env=env,
            timeout=600,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    (logs / "process.json").write_text(json.dumps(dict(code=r.returncode, mode=opts.mode, args=opts.args)))
    stdout = (logs / "stdout.txt").read_text("utf-8", "replace")
    stderr = (logs / "stderr.txt").read_text("utf-8", "replace")
    log = (logs / "engine.log").read_text("utf-8", "replace") if (logs / "engine.log").exists() else ""
    print(stdout[-1200:])
    if stderr:
        print(stderr[:900])
    if (
        r.returncode
        or stderr
        or not log
        or "ERROR:" in log
        or "WARNING:" in log
        or (opts.mode in ("window", "head") and "RESULT PASS" not in stdout)
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
