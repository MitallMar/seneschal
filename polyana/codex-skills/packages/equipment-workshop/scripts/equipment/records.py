"""Join the gear list, design notes, DI revisions and measured fits without changing DI."""

import re
from collections import Counter

from .common import HERE, read, require
from .recipes import tools
from .signatures import digest

BOOK = read(HERE / "items.json")
TOOLS = {ref: (recipe, limits) for ref, _, recipe, limits in tools()}


def roster(path):
    result = {}
    heading = None
    for line in path.read_text("utf-8-sig").splitlines():
        if line.startswith("## "):
            heading = line[3:]
        if not (line.startswith("|") and "`" in line):
            continue
        _, group, column, _ = line.split("|")
        for text in column.strip().split(" · "):
            match = re.fullmatch(r"`([A-Z]+[0-9]{2,})` (.+)", text)
            require(match, "unrecognized gear row: " + text)
            code, title = match.groups()
            require(code not in result, "duplicate roster code " + code)
            result[code] = {
                "title": title.split(" (")[0],
                "group": group.strip(),
                "section": heading,
                "versions": [],
            }
    require(result, "empty roster")
    return result


def slots(version):
    files = {f["slot"]: f["sha256"] for f in version["files"]}
    require(files and len(files) == len(version["files"]), "missing or duplicate slots")
    return files


def draft(catalog, code, ref=None):
    """Prepare a separate working record even before the next DI revision is indexed."""
    items = roster(catalog.root / "polyana/ustye/gear26/LIST.md")
    require(code in items, "unknown gear code")
    entry = {
        "profile": "study",
        "slots_sha256": None,
        "parent": None,
        "drawing": None,
        "construction": None,
        "unit": None,
        "axes": None,
        "fit": None,
        "outer_surface": None,
        "motion": None,
        "joint_limits": None,
        "neighbors": None,
        "contacts": None,
        "exceptions": [],
        "report": None,
        "decision": None,
    }
    if ref:
        canonical, v = catalog.resolve(ref)
        require(
            canonical == ref and catalog.cards[ref.split("@")[0]]["kind"] == "gear",
            "pin a gear revision",
        )
        known = BOOK["records"].get(ref.split("@")[0])
        require(not known or code == known["code"], "conflicting gear code")
        for s in slots(v):
            catalog.file(ref, s)
        entry["slots_sha256"] = digest(slots(v))
        if v["state"] == "concept":
            entry["profile"] = "drawing"
    return {"code": code, "title": items[code]["title"], "ref": ref, "entry": entry}


def index(catalog, book=BOOK):
    root = catalog.root / "polyana"
    items = roster(root / "ustye/gear26/LIST.md")
    for group, records in book["references"].items():
        source = "comfy/klein_mv/" + group + "/items.json"
        ids = {x["id"] for x in read(root / source)}
        for code, key in records.items():
            require(key in ids, "missing reference: " + key)
            items[code]["reference"] = "polyana/" + source + "#" + key
    gear = {k: c for k, c in catalog.cards.items() if c["kind"] == "gear"}
    require(
        gear.keys() == book["records"].keys(),
        "DI coverage differs: " + str(sorted(gear.keys() ^ book["records"].keys())),
    )
    for key, card in gear.items():
        record = book["records"][key]
        code = record["code"]
        require(code in items, "absent from gear list: " + code)
        versions = record["versions"]
        require(
            versions.keys() == {v["rev"] for v in card["versions"]},
            "missing revision " + key,
        )
        for v in card["versions"]:
            ref = key + "@" + v["rev"]
            data = versions[v["rev"]]
            require(
                data["slots_sha256"] == digest(slots(v)), "DI inputs changed: " + ref
            )
            stage = book["profiles"][data["profile"]]["stage"]
            require(
                (stage == "concept") == (v["state"] == "concept"), "wrong stage " + ref
            )
            for k in ("parent", "drawing"):
                if data.get(k) is not None:
                    require(
                        catalog.resolve(data[k])[0] == data[k],
                        "missing related version",
                    )
            items[code]["versions"].append(
                {
                    "ref": ref,
                    "title": card["title"],
                    "stage": stage,
                    "current": card["current"] == v["rev"],
                }
            )
    for ref, expected in book["sources"].items():
        _, source = catalog.resolve(ref)
        actual = slots(source)
        require(
            all(actual.get(s) == h for s, h in expected.items()),
            "donor or rig changed: " + ref,
        )
    for code, study in book["studies"].items():
        _, v = catalog.resolve(study["ref"])
        require(
            all(study["slots"].format(body=name) in slots(v) for name in book["rig01"]),
            "missing study meshes",
        )
        items[code]["study"] = study
    for entry in items.values():
        entry["status"] = (
            "registered"
            if entry["versions"]
            else "fixture"
            if "study" in entry
            else "reference"
            if "reference" in entry
            else "listed"
        )
    return items


def _fits(profile, names, files):
    if profile not in ("bracer", "watch"):
        return []
    fits = []
    for name in names:
        for mode in ("bare", "boot") if profile == "watch" else ("arm",):
            if profile == "watch":
                prefix = (
                    "" if name == "human_m" and mode == "boot" else f"{name}_{mode}_"
                )
            else:
                prefix = (
                    "" if name == "human_m" or "wide_recipe" in files else name + "_"
                )
            selection = {
                k: prefix + k
                for k in ("glb", "lod", "recipe", "master", "sculta", "sculta_lod")
            }
            if profile == "watch":
                selection["pose"] = name + "_" + mode + "_pose"
                if mode == "boot":
                    selection["shoe"] = name + "_shoes"
            elif "weights" in files:
                selection.update(
                    {
                        k: k
                        for k in (
                            "rigid",
                            "rigid_lod",
                            "wide_glb",
                            "wide_lod",
                            "wide_recipe",
                            "weights",
                            "plain",
                            "match",
                            "match_lod",
                        )
                    }
                )
            else:
                selection.update({k: prefix + k for k in ("dark", "dark_lod")})
            require(
                set(selection.values()) <= files.keys(), "missing fit assets " + name
            )
            fits.append({"body": BOOK["rig01"][name], "mode": mode, "slots": selection})
    return fits


def detail(catalog, ref, verify=False):
    ref, v = catalog.resolve(ref)
    key, rev = ref.split("@")
    record = BOOK["records"][key]
    data = record["versions"][rev]
    profile = data["profile"]
    card = catalog.cards[key]
    files = slots(v)
    out = {
        "ref": ref,
        "code": record["code"],
        "title": card["title"],
        "family": card["family"],
        "current": rev == card["current"],
        "state": v["state"],
        "rights": v["rights"],
        "origin": v["origin"],
        "note": v["note"],
        "primary": v["primary"],
        "joint_limits": None,
        "outer_surface": None,
        "author_approval": None,
        "exceptions": [],
        "case_studies": {
            k: r for k, r in BOOK["cases"].items() if ref in r["items"].values()
        },
        **BOOK["profiles"][profile],
        **data,
        "files": files,
        "local_files_verified": verify,
    }
    if ref in TOOLS:
        recipe, limits = TOOLS[ref]
        out.update(parameters=recipe, ranges=limits)
    sources = []
    if profile == "pass":
        sources.append(out["fit"]["actor"])
    if profile == "static":
        sources.append(out["fit"]["base"])
    if profile == "bracer":
        sources.append(out["construction"]["trophy"])
    out["sources"] = {name: BOOK["sources"][name] for name in sources}
    if profile in ("watch", "bracer"):
        names = ["orc_m"] if "wide_recipe" in files else BOOK["rig01"]
        out["fits"] = _fits(profile, names, files)
        if profile == "watch":
            out["joint_limits"] = ref + "/limits"
        for fit in out["fits"]:
            body, rig = catalog.resolve(fit["body"])
            fit["source"] = {s: slots(rig)[s] for s in ("glb", "bind")}
            if verify:
                for s in fit["source"]:
                    catalog.file(body, s)
    if verify:
        # DI verification alone does not vouch for a later multi-item experiment.
        for case in out["case_studies"].values():
            path = catalog.root / "polyana/ustye" / case["report"]
            require(
                path.is_file()
                and digest(path.read_text("utf-8-sig")) == case["report_text_digest"],
                "case report missing or changed: " + case["report"],
            )
            for other in case["items"].values():
                require(catalog.resolve(other)[0] == other, "unversioned case item")
            for state in case["states"].values():
                for meshes in state["meshes"].values():
                    for address in set(meshes):
                        catalog.file(*address.split("/"))
                if state["pose"] != "source":
                    catalog.file(*state["pose"].split("/"))
        for name, expected in out["sources"].items():
            for slot in expected:
                catalog.file(name, slot)
        for s in files:
            catalog.file(ref, s)
        out["recipes"] = {}
        for s in files:
            if profile in ("watch", "bracer", "weapon") and (
                s == "recipe" or s.endswith("_recipe")
            ):
                r = read(catalog.file(ref, s))
                parts = r.get("parts", {})
                out["recipes"][s] = {
                    "anchors_mm": r["anchors_mm"],
                    "raw": r["checks"],
                    "materials": sorted({p["material"] for p in parts.values()})
                    or None,
                    "groups": dict(Counter(p["part"] for p in parts.values())) or None,
                    "parts_sha256": digest(parts) if parts else None,
                    "profile_sha256": digest(r["profile"]) if "profile" in r else None,
                    "parts_source": ref + "/" + s + "#parts" if parts else None,
                }
                if ref in TOOLS:
                    require(
                        all(r[k] == value for k, value in out["parameters"].items()),
                        "different tool recipe " + ref,
                    )
        if profile == "watch":
            scores = read(catalog.file(ref, "motion"))
            out["trial_caps_deg"] = {
                BOOK["rig01"][n]: v["knee"] for n, v in scores.items()
            }
    return out


def query(catalog, key=None, *, verify=False, listing=False):
    items = index(catalog)
    if key is not None:
        if key in items:
            row = items[key]
            if not row["versions"]:
                if "study" in row:
                    study = row["study"]
                    ref, version = catalog.resolve(study["ref"])
                    selected = [study["slots"].format(body=n) for n in BOOK["rig01"]]
                    selected += ["limits", "motion", "cast", "design"]
                    row["fixture_files"] = {s: slots(version)[s] for s in selected}
                    if verify:
                        for s in selected:
                            catalog.file(ref, s)
                    row["fixture_verified"] = verify
                return {
                    "code": key,
                    **row,
                    "individual_di": None,
                    "construction": None,
                    "fit": None,
                    "motion": None,
                    "contacts": None,
                    "exceptions": [],
                }
            return {
                "code": key,
                **row,
                "versions": [
                    detail(catalog, r["ref"], verify) for r in row["versions"]
                ],
            }
        ref, _ = catalog.resolve(key)
        require(ref.split("@")[0] in BOOK["records"], "not a gear item")
        return detail(catalog, ref, verify)
    versions = [v for i in items.values() for v in i["versions"]]
    for v in versions:
        detail(catalog, v["ref"], verify)
    return {
        "schema": BOOK["schema"],
        "listed": len(items),
        "status": dict(Counter(i["status"] for i in items.values())),
        "gear_di": len(BOOK["records"]),
        "versions": len(versions),
        "stages": dict(Counter(v["stage"] for v in versions)),
        "verified_slots_including_rigs": len(catalog.inputs) if verify else None,
        **({"items": items} if listing else {}),
    }
