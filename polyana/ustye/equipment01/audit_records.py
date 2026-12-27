"""Independent replay on registered files and retained evidence. Never run archived code."""

import argparse
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1] / "codex-skills/packages/equipment-workshop/scripts"
sys.path.insert(0, str(SCRIPTS))
from equipment.catalog import Catalog
from equipment.common import read, require, save, sha
from equipment.delivery import verify
from equipment.joints import select_cap
from equipment.records import BOOK, query
from equipment.signatures import compare
from equipment.watch_profile import REF, edge, inspect, watch_slot

SAMPLES = {
    "Rest": 1,
    "Bend": 241,
    "Block": 145,
    "Climb": 77,
    "Walk": 165,
    "Watch": 321,
    "Turn": 289,
}


def raw_lines(c, work, name):
    failures = []
    metrics = read(c.file(REF, "straight"))
    for mode in ("boot", "bare"):
        root = work / "g08" / name / mode
        src = c.file(REF, watch_slot(name, mode, "recipe"))
        require(sha(root / "recipe.json") == sha(src), "changed recipe")
        recipe = read(src)
        for suffix in ("", "_lod"):
            path = root / ("raw" + suffix + ".glb")
            require(
                sha(path) == recipe["checks"]["raw" + suffix]["glb"], "raw mesh changed"
            )
            row = edge(path, recipe, raw=True)
            test = metrics[name + "_" + mode + suffix]["shield"]
            require(
                abs(row["max_mm"] - test["max_mm"]) < 1e-6, "shield measurement changed"
            )
            failures.append(row["max_mm"])
    return max(failures)


def coverage(c, work, name, watch, totals):
    modes = ["bare", "boot"]
    source_sha = watch["motion"]["source"]["pose"]
    shoe = sha(c.file(REF, name + "_shoes"))
    for mode in ["source", *modes]:
        folder = work / "checks05" / name / mode
        tests = read(folder / "hits.json")
        require(
            tests["source"] == watch["motion"][mode]["pose"]
            and tests["final"]
            and tests["rate"] == 2
            and tests["samples"] == SAMPLES
            and tests["boot"] == shoe,
            "wrong coverage or source",
        )
        active = modes if mode == "source" else [mode]
        expected = {m + s for m in active for s in ("", "_lod")}
        require(tests["tests"].keys() == expected, "missing mesh")
        counts = Counter()
        group = totals["source" if mode == "source" else "derived"]
        for key, row in tests["tests"].items():
            state, _, lod = key.partition("_")
            path = c.file(REF, watch_slot(name, state, lod or "glb"))
            require(
                row["mesh"] == sha(path)
                and row["body"] == 2478
                and row["pair"] == 1239
                and row["shoe"] == (2478 if state == "boot" else 0),
                "wrong export or pair counts",
            )
            controls = [(q["side"], q["kind"]) for q in row["controls"] if q["n"] > 0]
            require(
                set(controls)
                == {
                    (s, k)
                    for s in (".L", ".R")
                    for k in (("body", "shoe") if state == "boot" else ("body",))
                },
                "failed control",
            )
            for k in ("body", "shoe", "pair"):
                group[k] += row[k]
            for hit in row["fail"]:
                require(
                    mode == "source"
                    and hit["clip"] == "Climb"
                    and hit["kind"] == "body",
                    "unexpected collision",
                )
                counts["Climb.body"] += 1
                group["hits"] += 1
        require(
            dict(counts) == watch["motion"][mode]["archived_hits"],
            "wrong original hits",
        )
        if mode != "bare":
            boot = read(folder / "shoe.json")
            require(
                boot["cases"] == 1239 and (mode == "source" or not boot["fail"]),
                "wrong shoe coverage",
            )
            group["shoe_samples"] += boot["cases"]
            for key, fail in boot["fail"].items():
                group["boot_" + key] += len(fail)

    # Reconstruct the selection from individual tests, not just the saved winner.
    root = work / "limits05" / name
    selected = read(root / "selection.json")
    require(selected["source"] == source_sha, "wrong calibration source")
    trials = []
    for trial in selected["trials"]:
        cap = trial["cap"]
        counts = {}
        for mode, expected_count in trial["hits"].items():
            folder = root / (mode + str(cap))
            report = read(folder / "hits.json")
            require(
                report["samples"] == {"Climb": 77}
                and report["rate"] == 2
                and not report["final"]
                and report["source"] == sha(folder / "body.glb")
                and report["boot"] == shoe,
                "bad calibration inputs",
            )
            errors = []
            for s in ("", "_lod"):
                row = report["tests"][mode + s]
                require(
                    row["mesh"]
                    == sha(work / "g08" / name / mode / ("raw" + s + ".glb"))
                    and row["body"] == 154
                    and row["pair"] == 77
                    and row["shoe"] == (154 if mode == "boot" else 0),
                    "bad calibration mesh",
                )
                errors.extend(row["fail"])
            require(
                not any(h["kind"] == "shoe" and h["frame"] == 0 for h in errors),
                "check cut before motion",
            )
            counts[mode] = len(errors)
            require(counts[mode] == expected_count, "different calibration count")
        if "shoe" in trial:
            sh = read(root / ("boot" + str(cap) + ".json"))
            require(sh["cases"] == 77, "incomplete shoe test")
            counts["shoe"] = sum(map(len, sh["fail"].values()))
        # No rest hits in the final, separately checked surfaces above.
        trials.append({"cap": cap, "rest_hits": 0, "hits": counts})
    cap = select_cap(trials, ["boot", "bare", "shoe"])
    require(cap == selected["selected"] == watch["cap_trial_deg"], "wrong selected cap")
    return trials


def bracer(work, c):
    root = work / "Equipment01/accept/fit/45"
    report = verify(root)
    require(
        report["body"] == "DI-0045@rig01" and report["selected"] == "retry",
        "wrong E18 run",
    )
    for address, h in report["inputs"].items():
        require(sha(c.file(*address.split("/"))) == h, "wrong autofit source")
    result = {}
    for suffix in ("", "_lod"):
        original = read(root / "item/raw_hits.json")["results"]["item" + suffix]["fail"]
        new = read(root / "retry/raw_hits.json")["results"]["retry" + suffix]["fail"]
        require(
            len(original) == (15 if suffix else 13)
            and not new
            and all(
                x["clip"] == "Bend"
                and x["tag"] == ".R"
                and set(x["parts"]) == {"Wrap_belt1"}
                for x in original
            ),
            "unexpected retry trigger",
        )
        diff = compare(
            *(root / k / ("raw" + suffix + ".glb") for k in ("item", "retry"))
        )
        parts = diff["flat_parts_at_rest"]
        require(
            "Wrap_belt1" in parts["changed"]
            and {"Horn0_leaf0", "Hide_body", "Wrap_belt0"} <= set(parts["unchanged"]),
            "failed to isolate belt",
        )
        result["raw" + suffix] = {
            "parts": parts,
            "hits": len(original),
            "after": len(new),
            "frames": [original[0]["frame"], original[-1]["frame"]],
        }
    return result


def tools_and_finishes(c):
    checks = Counter()
    for ref, card in BOOK["records"].items():
        for revision, data in card["versions"].items():
            version = ref + "@" + revision
            if data["profile"] == "weapon":
                pairs = [("glb", "special"), ("lod", "special_lod")]
            elif revision == "pilot01":
                pairs = [
                    (fit["slots"][k], fit["slots"][other])
                    for fit in query(c, version)["fits"]
                    for k, other in (("glb", "dark"), ("lod", "dark_lod"))
                ]
            elif revision == "fit02":
                pairs = [
                    ("rigid", "match"),
                    ("rigid_lod", "match_lod"),
                    ("wide_glb", "wide_match"),
                    ("wide_lod", "wide_match_lod"),
                    ("glb", "control"),
                    ("lod", "control_lod"),
                ]
            else:
                continue
            for first, second in pairs:
                result = compare(c.file(version, first), c.file(version, second))
                require(
                    result["same_packed_geometry"] and "maps" in result["changed"],
                    "unexpected finish change " + version + "/" + first,
                )
                checks[card["code"]] += 1
    hammer = {}
    for slot in ("raw", "raw_lod"):
        diff = compare(*(c.file("DI-0097@" + rev, slot) for rev in ("v01", "v02")))
        parts = diff["flat_parts_at_rest"]
        require(
            "Steel_arch" in parts["changed"]
            and "Iron_footleft" in parts["changed"]
            and parts["unchanged"],
            "opening or supports did not change",
        )
        hammer[slot] = parts["changed"]
    return dict(checks), hammer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--art", type=Path)
    parser.add_argument("--work", type=Path, default=Path("C:/Polyana/_work/Ustye"))
    args = parser.parse_args()
    require(not args.out.exists(), "output already exists")
    c = Catalog(HERE.parents[2], args.art)
    summary = query(c, verify=True)
    print(summary, flush=True)
    results = {"inventory": summary, "bodies": {}}
    totals = {"source": Counter(), "derived": Counter()}
    for name, ref in BOOK["rig01"].items():
        watch = inspect(c, ref)
        root = args.work / "Greaves01"
        watch["raw_max_mm"] = raw_lines(c, root, name)
        watch["trials"] = coverage(c, root, name, watch, totals)
        results["bodies"][name] = watch
        print(
            name,
            watch["cap_trial_deg"],
            round(watch["raw_max_mm"], 5),
            round(watch["skin_difference_mm"], 4),
            flush=True,
        )
    for k, row in totals.items():
        require(
            row["body"] == 59472
            and row["shoe"] == row["pair"] == 29736
            and row["shoe_samples"] == 7434
            and row["hits"] == (1068 if k == "source" else 0)
            and row["boot_body"] == (488 if k == "source" else 0)
            and row["boot_self"] == (181 if k == "source" else 0),
            "different archive totals",
        )
    results["archived"] = totals
    results["bracer"] = bracer(args.work, c)
    results["finishes"], results["hammer"] = tools_and_finishes(c)
    save(args.out, results)
    print("RECORDS_OK", results["finishes"], totals)


if __name__ == "__main__":
    main()
