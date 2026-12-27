"""Second opinion. No imports from the builder. Compare actual files and explicit slots."""

import argparse
import hashlib
import json
import sqlite3
import struct
from collections import Counter
from pathlib import Path

from PIL import Image, ImageChops

U = Path(__file__).resolve().parents[1]
JOBS = [
    (f"DI-{i:04d}", "v01" if k != 4 else "v02", "")
    for k, i in enumerate((94, 95, 96, 97, 97, 98, 99, 104, 105, 106))
]
JOBS += [("DI-0107", "fit02", prefix) for prefix in ("", "wide_")]
JOBS += [
    ("DI-0107", "pilot01", prefix)
    for prefix in ("", "human_f_", "orc_m_", "orc_f_", "saive_m_", "saive_f_")
]


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def queue():
    db = U.parents[1] / ".cleaner-local/queue.sqlite"
    if not db.is_file():
        return set()
    with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as q:
        return {
            Path(p)
            for (p,) in q.execute("SELECT path FROM files WHERE status in ('pending','deleting')")
        }


def tangent_difference(old, new):
    """Report only the measured Bracer03 float-rounding case. Fail on any other drift."""
    a, b = old.read_bytes(), new.read_bytes()
    size = struct.unpack_from("<I", a, 12)[0]
    doc = json.loads(a[20 : 20 + size])
    index = doc["meshes"][0]["primitives"][0]["attributes"]["TANGENT"]
    accessor = doc["accessors"][index]
    view = doc["bufferViews"][accessor["bufferView"]]
    assert accessor["type"] == "VEC4" and accessor["componentType"] == 5126
    assert accessor["count"] == 12042 and view.get("byteStride", 16) == 16
    at = 28 + size + view.get("byteOffset", 0) + accessor.get("byteOffset", 0) + 3050 * 16 + 4
    assert a[:at] == b[:at] and a[at + 4 :] == b[at + 4 :], new
    assert a[at : at + 4] == struct.pack("<f", 0.9975) and b[at : at + 4] == struct.pack(
        "<f", 0.9976
    ), new
    return {"vertex": 3050, "component": "TANGENT.y", "old": 0.9975, "new": 0.9976}


def audit(out, art, previous):
    pending = queue()
    count = Counter()
    changed = {}
    drift = {}
    versions = set()

    def check(folder):
        record = read(folder / "report.json")
        assert record["finished"]
        versions.add(record["source_sha256"])
        for name, value in record["files"].items():
            f = folder / name
            assert f not in pending and digest(f) == value, (folder, name)
        return record

    def compare(ref, before, after):
        assert before not in pending and after not in pending
        assert before.read_bytes() == after.read_bytes(), (ref, after)
        count[ref] += 1

    for n, (code, rev, prefix) in enumerate(JOBS):
        folder = out / "frozen" / str(n)
        rep = check(folder)
        assert rep["item"] == code + "@" + rev and rep["prefix"] == prefix
        card = read(U / "library/catalog" / (code + ".json"))
        files = {f["slot"]: f for v in card["versions"] if v["rev"] == rev for f in v["files"]}

        def old(slot, files=files, prefix=prefix):
            row = files[prefix + slot]
            path = art / row["path"]
            assert path not in pending and digest(path) == row["sha256"]
            return path

        recipe = read(old("recipe"))
        assert recipe == read(folder / "recipe.json")
        count["recipe"] += 1
        for suffix in ("", "_lod"):
            compare("sculta", old("sculta" + suffix), folder / ("raw" + suffix + ".sculta"))
            raw = folder / ("raw" + suffix + ".glb")
            if code != "DI-0107":
                compare("raw", old("raw" + suffix), raw)
            else:
                assert digest(raw) == recipe["checks"]["raw" + suffix]["glb"]
                count["raw_recipe_sha256"] += 1
            base = "lod" if suffix else "glb"
            alternate = {"pilot01": "dark", "fit02": "match"}.get(rev, "special")
            if n == 10:
                compare("morph", old(base), folder / "drive" / ("steel" + suffix + ".glb"))
                compare(
                    "morph",
                    old("control" + suffix),
                    folder / "drive" / ("special" + suffix + ".glb"),
                )
                base = "rigid" + suffix
            compare("coated", old(base), folder / "coat" / ("steel" + suffix + ".glb"))
            compare(
                "coated", old(alternate + suffix), folder / "coat" / ("special" + suffix + ".glb")
            )
        if n == 10:
            for tag, k in [("weights", "straps"), ("plain", "plain")]:
                compare("controls", old(tag), folder / "drive" / (k + ".json"))
        reopen = read(folder / "reopen.json")
        assert reopen["packed"] == 12 and not reopen["external"] and len(reopen["reimport"]) == 4
        count["masters"] += 1
        icons = (
            [("icon", "steel"), ("icon_special", "special")]
            if n < 10
            else ([("icon", "icon")] if n < 12 else [("icon", "steel")] if n == 12 else [])
        )
        for slot, file in icons:
            with Image.open(old(slot)) as a, Image.open(folder / "coat" / (file + ".png")) as b:
                assert a.size == b.size
                d = ImageChops.difference(a.convert("RGBA"), b.convert("RGBA"))
                peaks = [t[1] for t in d.getextrema()]
                # Count changed RGB even when alpha is exactly equal.
                if any(peaks):
                    assert rev == "fit02" and max(peaks) == 1 and peaks[3] == 0
                    changed[prefix + slot] = sum(
                        any(px) for px in struct.iter_unpack("4B", d.tobytes())
                    )
                else:
                    count["identical_rgba"] += 1
    attempts = {}
    for i in range(43, 49):
        root = out / "fit" / str(i)
        rep = check(root)
        expected = "retry" if i == 45 else "item"
        assert rep["selected"] == expected and rep["body"] == f"DI-{i:04d}@rig01"
        attempts[i] = [p["collisions"] for p in rep["attempts"]]
        assert attempts[i] == ([28, 0] if i == 45 else [0])
        path = root / expected
        reference = previous / str(i) / expected
        for k in ("raw", "raw_lod"):
            for ext in (".sculta", ".glb"):
                compare("fit_sources", reference / (k + ext), path / (k + ext))
        for k in ("steel", "steel_lod", "special", "special_lod"):
            file = "coat/" + k + ".glb"
            deployed = art / "Bracer03" / read(root / "base/bind.json")["body"] / file
            compare("prior_work_vs_deployed", reference / file, deployed)
            if digest(reference / file) != digest(path / file):
                assert i == 47 and not k.endswith("_lod"), path / file
                drift[file] = tangent_difference(reference / file, path / file)
                continue
            compare("fit_coated", reference / file, path / file)
        for tag in ("raw", "final"):
            hits = read(path / (tag + "_hits.json"))
            assert (
                hits["source"] == digest(root / "base/body.glb")
                and hits["rate"] == hits["skip"] == 1
            )
            assert set(hits["results"]) == {expected, expected + "_lod"}
            for rec in hits["results"].values():
                assert rec["byclip"] == {
                    "Bend": 242,
                    "Block": 146,
                    "Climb": 78,
                    "Turn": 290,
                    "Walk": 166,
                    "Watch": 322,
                }
                assert rec["cases"] == 1244 and not rec["fail"] and min(rec["control"]) > 0
                assert (
                    rec["pair"]["cases"] == 622
                    and not rec["pair"]["fail"]
                    and rec["pair"]["control"] > 0
                )
                count[tag + "_body"] += rec["cases"]
                count[tag + "_pair"] += rec["pair"]["cases"]
    assert len(versions) == 1
    return {
        "source_sha256": versions.pop(),
        "counts": dict(count),
        "one_rgb_step": changed,
        "nonidentical_bracer03": drift,
        "attempts": attempts,
    }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("use without -O")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--art", type=Path, default=Path("C:/Polyana/Dolya/art"))
    p.add_argument("--previous", type=Path, default=Path("C:/Polyana/_work/Ustye/Bracer03"))
    a = p.parse_args()
    print(json.dumps(audit(a.out.resolve(), a.art, a.previous), indent=2))
