"""Read the Ustye catalog, MoCap04 scores and optional Outfit01 release, offline."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT.parent / "codex-skills/packages/equipment-workshop/scripts/equipment"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def catalog():
    cards = [read(f) for f in (ROOT / "library/catalog").glob("DI-*.json")]
    if not cards or len({c["id"] for c in cards}) != len(cards):
        raise ValueError("Missing or repeated DI")
    versions = set()
    for c in cards:
        revs = [v["rev"] for v in c["versions"]]
        if len(set(revs)) != len(revs) or c["current"] not in revs:
            raise ValueError(c["id"])
        versions.update((c["id"], rev) for rev in revs)
    gear = {c["id"] for c in cards if c["kind"] == "gear"}
    records = read(TOOLS / "items.json")["records"]
    workshop = {(k, r) for k, item in records.items() for r in item["versions"]}
    diff = {(k, r) for k, r in versions if k in gear} ^ workshop
    if diff or gear != set(records):
        raise ValueError(f"Check gear records: {sorted(diff)}")
    dt = (TOOLS / "stock/numbers.txt").read_text(encoding="utf-8-sig").splitlines()
    return {
        "cards": len(cards),
        "versions": len(versions),
        "kinds": Counter(c["kind"] for c in cards),
        "gear_versions": len(workshop),
        "stock_lines": len(dt),
    }


def mocap():
    with (ROOT / "workshop/mocap04/RESULTS.csv").open(
        encoding="utf-8-sig", newline=""
    ) as stream:
        rows = list(csv.DictReader(stream))
    report = {}
    seen = None
    for m in ("pair", "budget", "capture", "final"):
        subset = [r for r in rows if r["method"] == m]
        ids = {(r["key"], r["clip"]) for r in subset}
        if not ids or len(ids) != len(subset) or (seen is not None and seen != ids):
            raise ValueError(f"Inconsistent clips: {m}")
        seen = ids
        flags = [r["contact_ok"] for r in subset]
        if set(flags) - {"0", "1"}:
            raise ValueError(m)
        report[m] = [flags.count("1"), len(flags)]
    return report


def outfit(path):
    result = {}
    for mesh in ("detail", "lod"):
        raw = read(path / "checks/contacts.json")[mesh]
        model = path / "room/orc_m" / (mesh + ".glb")
        with model.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != raw["sha256"]:
                raise ValueError(f"Different GLB: {mesh}")
        pairs = raw["pairs"]
        names = {s for pair in pairs for s in pair}
        if (
            len(names) != 27
            or len(pairs) != 351
            or {tuple(sorted(pair)) for pair in pairs}
            != set(combinations(sorted(names), 2))
        ):
            raise ValueError("Check pair coverage")
        if set(raw["overlap"]) - {"/".join(pair) for pair in pairs}:
            raise ValueError("Unknown contact")
        delta = Counter()
        changes = {}
        for pair in pairs:
            k = "/".join(pair)
            samples = []
            for clip in ("Climb", "ClimbGear"):
                entries = raw["overlap"].get(k, {}).get(clip, [])
                if (
                    raw["coverage"][clip] != 77
                    or len({t for t, _ in entries}) != len(entries)
                    or any(
                        t * 2 not in range(77) or type(n) is not int or n <= 0
                        for t, n in entries
                    )
                ):
                    raise ValueError(f"Check samples: {mesh} {k} {clip}")
                samples.append(
                    [len(entries), max(entries, key=lambda x: x[1], default=None)]
                )
            a, b = [s[0] for s in samples]
            delta["more" if b > a else "less" if b < a else "equal"] += 1
            if a != b:
                changes[k] = samples
        result[mesh] = {"counts": delta, "changes": changes}
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--outfit", type=Path, help="Local Outfit01/v01 release")
    args = cli.parse_args()
    result = {"catalog": catalog(), "contact_ok": mocap()}
    if args.outfit:
        result["outfit"] = outfit(args.outfit)
    print(json.dumps(result, ensure_ascii=False))
