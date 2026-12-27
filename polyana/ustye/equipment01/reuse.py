"""Check assembly reuse and rejection through the public CLI and a standalone ZIP."""

import argparse
import copy
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

CLI = (
    Path(__file__).resolve().parents[2]
    / "codex-skills/packages/equipment-workshop/scripts/workshop.py"
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text("utf8"))


def exercise(out):
    out.mkdir(exist_ok=False, parents=True)
    results = {}

    def invoke(tag, *args, cli=CLI, error=None):
        run = subprocess.run(
            [sys.executable, "-I", "-B", "-X", "utf8", cli, *args],
            cwd=out,
            capture_output=True,
            encoding="utf-8",
            check=False,
            timeout=240,
        )
        text = run.stdout + run.stderr
        (out / (tag + ".log")).write_text(text, encoding="utf-8")
        if error is None:
            if run.returncode:
                raise RuntimeError(text[-700:])
            results[tag] = run.returncode
            return json.loads(run.stdout)
        if run.returncode != 2 or error not in text:
            raise RuntimeError(tag + " " + text[-700:])
        results[tag] = error

    def custom(label, d, **kwargs):
        path = out / (label + ".json")
        path.write_text(json.dumps(d), encoding="utf-8")
        invoke(label, "kit", path, out / label, **kwargs)

    invoke("bench", "kit", "bench", out / "bench", "--finish")
    src = out / "bench"
    data = read(src / "input.json")
    larger = copy.deepcopy(data)
    for row in larger["surface"]["radii"]:
        for i, value in enumerate(row):
            row[i] = value + 8
    custom("larger", larger)
    for suffix in ("", "_lod"):
        a = read(src / "parts.json")["raw" + suffix]
        b = read(out / "larger/parts.json")["raw" + suffix]
        assert a.keys() == b.keys()
        for k in a:
            assert a[k]["params"] == b[k]["params"] and a[k]["anchors"] != b[k]["anchors"]
    # Deliberately point to the wrong mount. The assembly remains connected.
    bad = copy.deepcopy(data)
    bad["groups"][4]["on"] = "edge"
    custom("wrong_support", bad, error="intended contact missing")
    assert not (out / "wrong_support/report.json").exists()
    assert all(not row["loose"] for row in read(out / "wrong_support/geometry.json").values())
    bad = copy.deepcopy(data)
    bad["groups"][4]["params"]["d"] = 40
    custom("loose", bad, error="loose")
    assert not (out / "loose/report.json").exists()
    for part, mat, args in [
        ("keeper", "Iron", {"lo": 10, "hi": 31, "a": -5, "b": 5, "d": 0, "th": 4}),
        ("stitch", "Edge", {"lo": 18, "hi": 22, "a": -2, "b": 2, "d": 0, "th": 1}),
        ("scute", "Horn0", {"lo": 10, "hi": 90, "a": 0, "spread": 45, "d": 0, "crest": 9}),
    ]:
        custom(
            part,
            dict(
                data, groups=[{"name": "piece", "id": part + "@1", "material": mat, "params": args}]
            ),
        )
    archive = out / "bench.zip"
    proof = invoke("pack", "pack", src, archive)
    assert proof["sha256"] == digest(archive)
    stage = out / "standalone"
    with zipfile.ZipFile(archive) as z:
        for record in z.infolist():
            dst = (stage / record.filename).resolve()
            assert dst.is_relative_to(stage) and not dst.exists()
            dst.parent.mkdir(exist_ok=True, parents=True)
            dst.write_bytes(z.read(record))
    invoke(
        "replay",
        "kit",
        stage / "run/input.json",
        out / "replay",
        "--finish",
        cli=stage / "workshop.py",
    )
    checks = {}
    for key in ["raw", "raw_lod"]:
        for ext in (".sculta", ".glb"):
            name = key + ext
            checks[name] = digest(src / name) == digest(out / "replay" / name)
    for name in ("steel", "steel_lod", "special", "special_lod"):
        file = "coat/" + name + ".glb"
        checks[file] = digest(src / file) == digest(out / "replay" / file)
    assert all(checks.values())
    invoke("verify", "verify", src)
    invoke("already_exists", "kit", "bench", src, error="output already exists")
    invoke("verify_after", "verify", src)
    dirty = out / "dirty"
    dirty.mkdir()
    (dirty / "report.json").write_bytes((src / "report.json").read_bytes())
    for name in read(src / "report.json")["files"]:
        file = dirty / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes((src / name).read_bytes() + (b"!" if name == "raw.glb" else b""))
    invoke("corrupt", "verify", dirty, error="changed file raw.glb")
    invoke("bad_id", "parts", "pin@2", error="unknown part")
    invoke(
        "span",
        "build",
        "E31/svod",
        out / "invalid",
        "--set",
        "half=112",
        "--set",
        "span=148",
        error="span does not fit",
    )
    assert not (out / "invalid").exists()
    result = {"checks": results, "matches": checks, "archive": proof["sha256"]}
    (out / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    if not __debug__:
        raise SystemExit("run without -O")
    exercise(p.parse_args().out.resolve())
