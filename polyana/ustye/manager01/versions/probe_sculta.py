"""Isolated Windows replay of the December Sculta transition. Writes only a new test folder."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
USTYE = HERE.parents[1]
SCRIPTS = USTYE.parent / "codex-skills/packages/equipment-workshop/scripts"
sys.path.insert(0, str(HERE))
import tool_paths as paths
from tool_paths import digest, read, require

# Independent outputs from the 0.6.0 comparison in UPDATE-29.md, not the current run.
EXPECTED = ["8c27da4830cb33d874afa91e767de970c5a74e6f702eee621252a0251798b100",
            "bb382e80f3b4c54dd9b20510431860571c7a207118fc308941aa114f3be95cba"]


def save(path, data):
    with path.open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def workshop(script, *args, root=None, reject=None):
    env = os.environ.copy()
    if root is not None:
        env["USTYE_TOOLS_ROOT"] = str(root)
    p = subprocess.run([sys.executable, "-B", "-X", "utf8", script, *args], cwd=USTYE, env=env,
                       capture_output=True, encoding="utf-8", timeout=90)
    if reject:
        require(p.returncode == 2 and reject in p.stderr, p.stderr or p.stdout)
        return
    require(p.returncode == 0 and not p.stderr, p.stderr or p.stdout)
    return json.loads(p.stdout)


def hashes(out):
    return [digest(out / f"raw{s}.glb") for s in ("", "_lod")]


def fixture(base, out):
    """Recreate only the five raw DI slots in a new local tree. Check every byte against Git."""
    version = next(v for v in read(USTYE / "library/catalog/DI-0094.json")["versions"]
                   if v["rev"] == "v01")
    slots = {f["slot"]: f for f in version["files"]}
    family = read(USTYE / "hammer01/family.json")
    recipe = read(base / "recipe.json")
    original = {**family["common"], **family["items"]["brus"], "slug": "brus",
                **{k: recipe[k] for k in ("anchors_mm", "checks", "tool", "axes")}}
    require(recipe == original, "different hammer recipe")
    for slot in ("recipe", "raw", "raw_lod", "sculta", "sculta_lod"):
        target = out / slots[slot]["path"]
        require(target.resolve().is_relative_to(out), "bad DI slot")
        target.parent.mkdir(parents=True, exist_ok=True)
        if slot == "recipe":
            target.write_text(json.dumps(original, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\r\n")
        else:
            shutil.copyfile(base / target.name, target)
        require(digest(target) == slots[slot]["sha256"], "DI mismatch " + slot)
    return [slots[k]["sha256"] for k in ("raw", "raw_lod")]


def donors(out):
    """Run only the built-in hardware fixtures, without reading the art tree or rebuilding DT."""
    sys.path.insert(0, str(SCRIPTS))
    from equipment.stock import register, compose, js, digest as key
    from equipment.tooling import select
    tool = select("dt")
    require(tool.version == "0.5.1", "wrong DT pin")
    out.mkdir()
    lib = register.Library(out)
    lib.by_id.update({name: {} for name in register.STOCK})
    register.kit(lib, tool)
    require(len(lib.items) == 8 and all(all(item["levels"].values()) for item in lib.items.values()),
            "incomplete DT fixtures")
    book = lib.book
    book["alias"] = {}
    book["revision"] = key(book)
    js(out / "stock.js", "equipmentStock", book)
    js(out / "shapes.js", "equipmentShapes", lib.pool)
    save(out / "sources.json", lib.programs)
    config = dict(schema="equipment.mix/1", revision=book["revision"], base="pin@1", add=[])
    built = compose.emit(out, out / "new", config, ("detail", "lod"))
    require(all(v["sculta"] for v in built.values())
            and read(out / "new/tool.json") == select().passport(), "wrong new assembly")
    return len(lib.items)


def probe(out, script):
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    before = digest(paths.BOOK)
    active, old = paths.resolve("Sculta"), paths.resolve("Sculta", role="previous")
    require((active.version, old.version) == ("0.6.0", "0.5.1"), "use the 29 December baseline")
    book = read(paths.BOOK)
    record = book["tools"]["Sculta"]
    root = out / "Другой корень"
    for tool in (old, active):
        target = root / record["versions"][tool.version]["path"]
        target.parent.mkdir(parents=True)
        shutil.copyfile(tool.path, target)
        require(digest(target) == tool.sha256, "copy failed")
    # Start with the old version. No trial can write the real registry.
    repo = out / "copy"
    local = repo / "polyana/ustye"
    snapshot = local / "manager01/versions/tools.json"
    snapshot.parent.mkdir(parents=True)
    (local / "library/catalog").mkdir(parents=True)
    for key in ("manager01/versions/tool_paths.py", "library/registry.py", "library/catalog/DI-0094.json"):
        shutil.copyfile(USTYE / key, local / key)
    record.update(current=old.version, previous=None)
    save(snapshot, book)

    def choose(role="current"):
        return paths.resolve("Sculta", role=role, book=snapshot, root=root)

    def build(label, *options, item="E31/brus", entry=script):
        folder = out / label
        result = workshop(entry, *options, "build", item, folder, root=root)
        require(result["tool"] == read(folder / "tool.json"), "bad passport")
        workshop(entry, "verify", folder, root=root)
        return result

    first = build("first", "--repo", repo)
    require(first["tool"] == old.passport(), "wrong start")
    old_hashes = fixture(out / "first", out / "art")
    trial = build("trial", "--sculta", paths.resolve("Sculta", root=root).path)
    require(trial["tool"] == active.passport() and old_hashes != EXPECTED, "weak control")
    for suffix in ("", "_lod"):
        name = f"raw{suffix}.sculta"
        require(digest(out / "first" / name) == digest(out / "trial" / name), "different inputs")

    def change(label, version, tested, expected):
        if hashes(tested) != expected or read(tested / "tool.json")["version"] != version:
            return False
        state = read(snapshot)
        row = state["tools"]["Sculta"]
        row.update(previous=row["current"], current=version)
        copy = out / (label + ".json")
        save(copy, state)
        selected = paths.resolve("Sculta", book=copy, root=root)
        require(selected.passport() == read(tested / "tool.json"), "different binary")
        require(paths.resolve("Sculta", role="previous", book=copy, root=root) == choose(), "rollback")
        os.replace(copy, snapshot)
        return True

    initial = digest(snapshot)
    require(not change("bad", active.version, out / "trial", [EXPECTED[0], "0" * 64])
            and digest(snapshot) == initial, "accepted failed LOD")
    require(change("good", active.version, out / "trial", EXPECTED), "failed control")
    require(choose().passport() == active.passport() and choose("di") == choose("dt") == choose("previous"),
            "wrong roles")
    build("new", "--repo", repo)
    build("continued", "--repo", repo, "--tool-passport", out / "first/tool.json")
    require(hashes(out / "new") == EXPECTED and hashes(out / "continued") == old_hashes, "series drift")
    replay = build("di", "--art", out / "art", item="DI-0094@v01")
    require(len(replay["comparison"]) == 5 and hashes(out / "di") == old_hashes, "DI replay")
    workshop(script, "--sculta", active.path, "--art", out / "art", "build", "DI-0094@v01",
             out / "invalid", root=root, reject="unapproved override")
    require(not (out / "invalid").exists(), "unexpected output")
    require(change("rollback", old.version, out / "di", old_hashes), "rollback failed")
    require(choose().passport() == old.passport() and choose("previous").passport() == active.passport()
            and choose("dt") == choose("di") == choose(), "archive followed previous")
    build("restored", "--repo", repo)
    require(hashes(out / "restored") == old_hashes, "not restored")
    archive = out / "old.zip"
    workshop(script, "pack", out / "first", archive, root=root)
    with zipfile.ZipFile(archive) as z:
        require(not z.testzip() and "run/tool.json" in z.namelist(), "incomplete archive")
        z.extractall(out / "portable")
    build("reopen", entry=out / "portable/workshop.py")
    require(hashes(out / "reopen") == old_hashes, "archive used current")
    count = donors(out / "donors")
    require(digest(paths.BOOK) == before and active.verify() and old.verify(), "original changed")
    result = dict(donor_pairs=count, di_slots=5, current=EXPECTED, replay=old_hashes,
                  failed_lod="rejected", series="pinned", rollback="verified", archive="verified")
    save(out / "result.json", result)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    print(json.dumps(probe(cli.parse_args().out, SCRIPTS / "workshop.py"), indent=2))
