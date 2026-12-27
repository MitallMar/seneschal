"""E18 only. Both arms, both meshes, all Rig01 clips. No hidden per-body edits."""

from .common import fresh, read, require, sha
from .recipes import pattern


def target(catalog, item, body):
    ref, _ = catalog.resolve(item)
    require("@" in item and ref == "DI-0107@fit02", "fit requires DI-0107@fit02 explicitly")
    actor, bind = catalog.rig(body)
    return ref, actor, bind


def prepare(catalog, ref, actor, path):
    base = fresh(path / "base")
    for key, name in [("glb", "body.glb"), ("bind", "bind.json")]:
        catalog.copy(actor, key, base / name)
    source = catalog.data(ref, "data/pattern.json")
    require(
        source == catalog.file(ref, "pattern").read_bytes(), "pattern differs from frozen fit02"
    )
    (path / "pattern.json").write_bytes(source)


def check_hits(folder, key, expected):
    checks = read(folder / (key + ".json"))
    require(
        checks["source"] == sha(folder.parent / "base/body.glb"), "contact test used wrong body"
    )
    records = checks["results"]
    require(set(records) == {folder.name, folder.name + "_lod"}, "missing LOD test")
    hits = []
    for result in records.values():
        require(
            result["byclip"] == expected and result["cases"] == sum(expected.values()),
            "incomplete frames",
        )
        require(
            len(result["control"]) == 2 and min(result["control"]) > 0,
            "negative controls did not collide",
        )
        pair = result["pair"]
        require(
            pair["cases"] * 2 == result["cases"] and pair["control"] > 0,
            "incomplete R/L contact test",
        )
        require(not pair["fail"], f"left/right contact, see {folder}/{key}.json")
        hits.extend(result["fail"])
    return hits


def retry(profile, hits):
    if not hits or not all(set(row["parts"]) == {"Wrap_belt1"} for row in hits):
        return False
    z = profile["belt_z"]
    z[1] = max(z[0] + 30, min(row["axial"][0] for row in hits) - 23.0)
    return True


def fit(catalog, pipe, item, body, out, finish=False):
    from .automatic import fit_surface
    from .glb import Glb

    ref, actor, bind = target(catalog, item, body)
    path = fresh(out)
    prepare(catalog, ref, actor, path)
    g = Glb(path / "base/body.glb")
    expected = {k: 2 * (round(g.duration(k) * 60) + 1) for k in g.clips}
    # bind.json only lists three authored tracks. The exported GLB also includes
    # Block, Climb and Walk. Check every clip and both endpoints independently.
    require(
        expected
        == {"Bend": 242, "Block": 146, "Climb": 78, "Turn": 290, "Walk": 166, "Watch": 322},
        "Rig01 clip mismatch",
    )
    pipe.blender_job("scan", path, "auto")
    survey = read(path / (bind["body"] + ".json"))
    require(
        survey["source"] == g.sha and len(survey["labels"]) == sum(expected.values()),
        "incomplete survey",
    )
    profile = pipe.stage("surface", fit_surface, path, bind["body"])
    attempts = []
    for phase in ("item", "retry"):
        folder = fresh(path / phase)
        pipe.generate(folder, "auto", pattern(profile))
        pipe.blender_job("audit", folder, "auto")
        pipe.blender_job("raw_hits", folder, "auto")
        hits = check_hits(folder, "raw_hits", expected)
        gaps = [row for v in read(folder / "contacts.json").values() for row in v["missing"]]
        attempts.append(
            {
                "phase": phase,
                "collisions": len(hits),
                "belt_z": list(profile["belt_z"]),
                "frame_gaps_mm": gaps,
            }
        )
        if phase == "item" and retry(profile, hits):
            continue
        require(not hits, f"body contact, see {folder}/raw_hits.json")
        require(
            all(row[2] <= 0.1 for row in gaps), "frame clearance over 0.1 mm, see contacts.json"
        )
        break
    if finish:
        pipe.finish(folder, "auto", catalog, ref)
        pipe.blender_job("final_hits", folder, "auto")
        require(not check_hits(folder, "final_hits", expected), "contact in finished mesh")
    return pipe.report(
        path,
        catalog,
        item=ref,
        body=actor,
        selected=phase,
        attempts=attempts,
        cases=2 * sum(expected.values()),
        pair_cases=sum(expected.values()),
        per_mesh=expected,
        finished=finish,
        scope="E18 on bare forearms, both sides at 60 Hz. No dynamics or outfit.",
    )
