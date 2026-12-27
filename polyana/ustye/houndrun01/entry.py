"""Create the review record and a version draft after opening the final Godot project."""

from pathlib import Path
import json, sys, hashlib

home, folder, qa = map(Path, sys.argv[1:4])


def read(file):
    return json.loads(file.read_text("utf-8"))


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


dest = home / "v01"
source = folder / "binds.bin"
assert sha(source) == sha(qa / "binds.bin")
chest = read(qa / "chest.json")
res = read(folder / "comparison.json")
check = read(folder / "ground.json")
assert check["passed"] and len(check["joins"]) == 457
assert res["hashes"]["Hound.glb"] == sha(dest / "Hound.glb")
assert res["hashes"]["motion.json"] == sha(dest / "motion.json")
assert read(dest / "native.json")["sha256"] == sha(dest / "Hound.blend")
for name, r in chest.items():
    for part, before in r["before"].items():
        after = r["after"][part]
        assert len(after) == len(before) and not any(y and not x for x, y in zip(before, after))
        res["checks"][name][part] = [sum(x > 0 for x in before), sum(y > 0 for y in after)]
    res["checks"][name]["ground"] = check["data"][name]
res.update(
    version="DI-0001@v11",
    source="DI-0001@v10",
    samples=check["samples"],
    joins=len(check["joins"]),
    binds_sha256=sha(source),
    native=read(dest / "native.json"),
    movie=read(dest / "encoded.json"),
    stance=read(dest / "stance.json"),
    mirror=read(dest / "mirror.json"),
)
(dest / "checks.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
slots = [
    ("glb", "model", "Гончая M · 33 движения", "v01/Hound.glb"),
    ("blend", "rig", "Исходник Blender с выбором выноса", "v01/Hound.blend"),
    ("motion", "motion", "Путь, опора и события", "v01/motion.json"),
    ("reach", "image", "Правый вынос · кадр 3", "Вынос.png"),
    ("detail", "image", "Кадр 20,75 до и после", "Кадр 20,75.png"),
    ("video", "movie", "Бег и сгиб запястья · 60 Гц", "Бег.mp4"),
    ("proof", "report", "Опоры, цепь, сетка и сверка симметрии", "v01/checks.json"),
]
files = [dict(slot=k, role=r, label=l, path="HoundRun01/" + p) for k, r, l, p in slots]
files.append(
    dict(slot="terms", role="report", label="Происхождение и условия", path="Hound01/90-review/RIGHTS.md")
)
record = dict(
    id="DI-0001",
    version=dict(
        rev="v11",
        state="tested",
        rights="review",
        origin="HoundRun01 v01 · DI-0001@v10",
        note="Правый вынос в беге и четырёх переходах. В кадре 20,75 сгиб 12,1°, при выносе и касании 12°. Левую лапу, веса, 28 остальных действий и время опор сохранили. Путь из motion.json применить один раз. В ранней части перехода с рыси остался прежний сгиб. Художественный выбор открыт.",
        primary="glb",
        poster="reach",
        files=files,
    ),
)
(home / "entry.json").write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
print("ENTRY READY", len(files))
