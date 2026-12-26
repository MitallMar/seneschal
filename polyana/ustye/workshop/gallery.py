"""Plan repeatable Godot stills, validate a complete set and write an offline viewer."""
import hashlib
import json
import struct
from pathlib import Path

from engine import shoot
from measure import require


def plan(models, report):
    jobs = {}
    for row in report["models"]:
        key = row["id"]
        m = models[key]
        if not m.get("poses"):
            continue
        queue = jobs[key] = []
        size = m.get("portrait_m", max(row["size_m"])*1.25)
        for light in ["day", "camp", "ink"]:
            for span in (1, 16, 32):
                for angle in (0, 90, 180, 270):
                    for i, (label, phase) in enumerate(m["poses"]):
                        queue.append(dict(label=label, phase=phase, light=light, angle=angle, size=size,
                                          span=span, filename=f"{key}_{light}_{span}_{angle}_{i}.png"))
        worst, label = max((seg["peaks"]["skin"]["mm"], name) for name, seg in row["segments"].items())
        peak = row["segments"][label]["peaks"]["skin"]
        queue.append(dict(label=label, phase=peak["phase"], angle=90, span=1, size=size, light="day",
                          filename=key + "_peak.png"))
        row["peak"] = dict(clip=row["segments"][label]["clip"], **peak)
    if report["controls"]:
        for key in ["RAW", "SHIFT"]:
            peak = report["controls"][key]["segments"]["move"]["peaks"]["sink"]
            for name in [key, "F02"]:
                jobs.setdefault(name, []).append(dict(label="move", phase=peak["phase"], angle=90,
                    span=0, light="day", bone=peak["bone"], filename=f"control_{key}_{name}.png"))
    return jobs


def validate(out, jobs):
    files = [j["filename"] for group in jobs.values() for j in group]
    require(set(files) == {p.name for p in (out / "frames").glob("*.png")}, "Отсутствуют кадры")
    hashes = {}
    for name in files:
        data = (out / "frames" / name).read_bytes()
        require(data.startswith(b"\x89PNG\r\n\x1a\n") and b"IEND" in data[-12:] and
                struct.unpack(">II", data[16:24]) == (640, 360), "Повреждён PNG " + name)
        hashes[name] = hashlib.sha256(data).hexdigest()
    for key in jobs:
        distinct = {h for k, h in hashes.items() if k.startswith(key + "_")}
        require(not distinct or len(distinct) >= 3, "Одинаковые кадры " + key)
    return hashes


def write_html(out, report):
    data = json.dumps(report, ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
    html = Path(__file__).with_name("viewer.html").read_text(encoding="utf8")
    (out / "index.html").write_text(html.replace("/*DATA*/", data), encoding="utf8")


def render(exe, out, models, report):
    jobs = plan(models, report)
    (out / "shots.json").write_text(json.dumps(jobs, indent=2), encoding="utf8")
    if jobs:
        shoot(exe, out, sum(map(len, jobs.values())))
    report["frames"] = validate(out, jobs) if jobs else {}
    report["poses"] = {m["id"]: m["poses"] for m in models.values() if m.get("poses") and not m.get("control")}
    write_html(out, report)
