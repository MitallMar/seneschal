"""Local read-only audit of a selected export. Writes only to a new run directory."""
import argparse
import copy
import csv
import json
import re
import runpy
import shutil
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from engine import probe, shift26_roof
from measure import assess, file_hash, read_tracks, require, shift_paw, transfer

inspect_glb = runpy.run_path(str(HERE.parent / "shift26/00-stage/source/glbcheck.py"))["read"]


def load(path):
    return json.loads(path.read_bytes(), parse_constant=lambda v: require(False, "Nonfinite " + v))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf8")


def local(root, name):
    f = (root / name).resolve(strict=True)
    require(f.is_file() and f.is_relative_to(root), f"Вход вне корня · {name}")
    return f


def checked(root, row):
    src = local(root, row["file"])
    require(file_hash(src) == row["sha256"], f'{row["file"]} · SHA-256 не совпадает')
    return src


def prepare(profile, root, stage):
    require(__debug__, "Запрещён -O, он отключает проверки GLB")
    selection = load(local(root, profile["selection"])) if "selection" in profile else None
    ledger = None
    if "ledger" in profile:
        with local(root, profile["ledger"]).open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f, delimiter=";"))
        ledger = {r["Код"]: r for r in rows}
        require(len(ledger) == len(rows), "Повтор кода в ведомости")
    models = {}
    for spec in copy.deepcopy(profile["models"]):
        code = spec["id"]
        require(re.fullmatch("[A-Z][A-Z0-9_]{0,31}", code) and code not in models and code != "REF",
                "Неверный или повторный код " + code)
        src = checked(root, spec)
        if "segments" in spec:
            if selection is not None:
                for key, value in (("model", src.stem), ("rig", spec.get("rig")), ("tex", spec.get("tex"))):
                    require(selection[code].get(key) == value, f"{code} · расходится {key} в выборе")
            if ledger is not None:
                entry = ledger[code + "-GLB"]
                require(entry["Статус"] not in ("Отклонено", "Отложено") and
                        entry["SHA256"].lower() == spec["sha256"] and
                        file_hash(local(root, entry["Файл и версия"])) == spec["sha256"],
                        f"{code} · расходится ведомость")
            points = load(checked(root, dict(file=spec["anchors"], sha256=spec["anchors_sha256"])))
            require(spec["segments"] and len(points) == spec["feet"] > 0 and spec["limit_mm"] > 0,
                    code + " · нет опор или допуска")
            require(all(len(a["local"]) == 3 for a in points.values()), code + " · неверные координаты")
            spec["points"] = points
        elif selection and code in selection and selection[code].get("model"):
            raise ValueError(f"{code} · в выборе есть модель, для неё нужен профиль движения")
        target = stage / (code + ".glb")
        shutil.copyfile(src, target)
        require(file_hash(target) == spec["sha256"], "Ошибка копирования " + code)
        models[code] = spec
    require(models, "Нет объектов")
    return models


def challenges(models, stage, root):
    require("F02" in models and not {"RAW", "SHIFT"} & models.keys(), "Нужен профиль Shift26")
    m = models["F02"]
    for key in ("RAW", "SHIFT"):
        c = dict(m, id=key, keep_keys=(key == "SHIFT"), control=True)
        dst = stage / (key + ".glb")
        if key == "RAW":
            shutil.copyfile(stage / "F02.glb", dst)
        else:
            shift_paw(stage / "F02.glb", dst)
            c["sha256"] = file_hash(dst)
        models[key] = c
    try:
        checked(root, dict(file="00-stage/Etude/animals/F02_v02.glb", sha256=m["sha256"]))
    except ValueError as exc:
        require("SHA-256" in str(exc), "Неверная причина отказа")
    else:
        raise ValueError("Подмена версии не выявлена")


def observed_controls(results):
    raw = results["RAW"]["segments"]["move"]
    shift = results["SHIFT"]["segments"]["move"]
    missed = {k: [round(v*30) for v in x["missing"]] for k, x in raw["tracks"].items()}
    checks = {"wrong_version": True,
              "lost_ticks": missed == {"upper.L1": [17], "upper.R1": [8]},
              "lost_support": {"sink", "skin"} <= set(raw["issues"]),
              "shifted_paw": "contact" in shift["issues"] and
                             shift["peaks"]["contact"]["bone"] == "paw.R1"}
    return {"checks": checks, "RAW": results["RAW"], "SHIFT": results["SHIFT"]}


def verify(args, out):
    profile = load(args.profile)
    root = args.root.resolve(strict=True)
    stage = out / "stage"
    stage.mkdir()
    (out / "tmp").mkdir()
    save(out / "profile.json", profile)
    models = prepare(profile, root, stage)
    if args.challenge:
        challenges(models, stage, root)
    if args.studio and "reference" in profile:
        ref = checked(root, profile["reference"])
        inspect_glb(ref)
        shutil.copyfile(ref, stage / "REF.glb")
        require(file_hash(stage / "REF.glb") == profile["reference"]["sha256"], "Подмена мерки")
    tracks, geometry = {}, {}
    for key, m in models.items():
        p = stage / (key + ".glb")
        g = geometry[key] = inspect_glb(p)
        require(g["sha256"] == m["sha256"] and g["triangles"] == m.get("triangles", g["triangles"]),
                key + " · состав GLB")
        require(bool(g["clips"]) == bool(m.get("segments")), key + " · нет описания клипов")
        tracks[key] = read_tracks(p)
        for seg in m.get("segments", {}).values():
            require(seg["clip"] in g["clips"], key + " · нет клипа " + seg["clip"])
        if args.studio and m.get("poses"):
            require(len(m["poses"]) == 3 and all(k in m["segments"] and 0 <= t <= 1
                    for k, t in m["poses"]), key + " · неверные фазы показа")
    save(out / "geometry.json", geometry)
    save(stage / "models.json", list(models.values()))
    version = probe(args.godot.resolve(), out, list(models.values()))
    raw = load(out / "samples.json")
    require(raw.keys() == models.keys(), "Неполный ответ Godot")
    results, positions = {}, {}
    for key, m in models.items():
        results[key], positions[key] = assess(m, raw[key], geometry[key], tracks[key])
        require(file_hash(stage / (key + ".glb")) == m["sha256"], key + " · GLB изменился")
        if not m.get("control"):
            checked(root, m)
    pairs = [transfer(rule, models, tracks, positions) for rule in profile.get("transfers", [])]
    controls = observed_controls(results) if args.challenge else None
    rows = [v for k, v in results.items() if not models[k].get("control")]
    ok = not any(r["issues"] for r in rows + pairs) and (controls is None or all(controls["checks"].values()))
    require(profile.get("fixture") in (None, "shift26-roof"), "Неизвестный сценарий")
    roof = shift26_roof(args.godot.resolve(), out) if profile.get("fixture") else None
    report = dict(passed=ok, coverage="partial" if any(r["skipped"] for r in rows) else "listed_clips",
                  engine=version, models=rows, transfers=pairs, controls=controls, roof=roof, frames={})
    if args.studio:
        from gallery import render
        render(args.godot.resolve(), out, models, report)
    save(out / "report.json", report)
    for r in rows:
        print(r["id"], r["triangles"], r["issues"] or "OK")
    if controls:
        print(controls["checks"])
    print(("PARTIAL" if report["coverage"] == "partial" else "PASS") if ok else "FAIL",
          out / "report.json")
    return 0 if ok else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=HERE / "shift26.json")
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--challenge", action="store_true", help="контрольные дефекты Shift26")
    parser.add_argument("--studio", action="store_true", help="кадры и интерактивный отчёт")
    args = parser.parse_args()
    out = args.out.resolve()
    try:
        require(not out.is_relative_to(args.root.resolve()), "Выберите папку вне исходников")
        out.mkdir(parents=True, exist_ok=False)
    except (OSError, ValueError) as e:
        parser.error(str(e))
    try:
        return verify(args, out)
    except (OSError, ValueError, AssertionError, RuntimeError, KeyError, IndexError, TypeError, struct.error,
            subprocess.TimeoutExpired) as e:
        reason = f"{type(e).__name__} · {e}"
        save(out / "failure.json", dict(passed=False, error=reason))
        print(reason, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
