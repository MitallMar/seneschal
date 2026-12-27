"""Rebuild the M2 research results from the frozen files. All outputs live outside the repository."""

import argparse
import json
import platform
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import archive
import battery
import capture_check
import coupling
import mobility
import reach
import rhythm
import risk
import scipy
import surface
import transfer
import trunk
from brief import brief
from tracks import HERE, KEYS, OUT, Rig, key, loaded, np, read, require, sha, write


def outputable(d):
    def convert(item):
        if isinstance(item, np.generic):
            return item.item()
        raise TypeError(type(item).__name__)

    return json.loads(json.dumps(d, default=convert, allow_nan=False))


def gather():
    items = loaded()
    return {k: Rig(items[v], k) for k, v in KEYS.items()}, Rig(items["DI-0001@v10"], "Hound")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--blender", type=Path, default=Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
    )
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--reuse-labels", action="store_true")
    parser.add_argument(
        "--viewer", action="store_true", help="Recompile only the local viewer from current data."
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    require(
        not args.out.resolve().is_relative_to(HERE.parents[4]), "keep measurements outside the repository"
    )
    start = time.perf_counter()

    def say(*s):
        print(f"{time.perf_counter() - start:.1f}", *s, flush=True)

    labels = args.out / "intersections.json"
    if not (args.reuse_labels or args.viewer):
        write(labels, surface.blank_control())
    raw = read(labels)
    rigs, before = gather()
    say("loaded")
    report = args.out / "study.json"
    if not args.viewer:
        data = {
            "inputs": sha(HERE / "inputs.json"),
            "software": {
                "python": platform.python_version(),
                "scipy": scipy.__version__,
                "numpy": np.__version__,
            },
        }
        data["archive"] = archive.history()
        data["checks"] = {k: r.check() for k, r in rigs.items()}
        data["order"] = archive.order(rigs["Hound"], args.blender)
        data["ranks"] = archive.ranks(args.blender)
        data["origins"] = archive.origins(rigs, before)
        say("archives, control perturbations and marker ranks")
        data["motion"] = {k: mobility.survey(r) for k, r in rigs.items()}
        data["trunk"] = trunk.verify(rigs)
        data["battery"] = battery.report(rigs)
        data["coupling"] = {k: coupling.inspect(r) for k, r in rigs.items()}
        data["witness"] = coupling.stop_case(rigs["Hound"])
        data["stress"] = {k: reach.stress(r) for k, r in rigs.items()}
        say("mobility and conditional bounds")
        data["rhythm"] = rhythm.experiments(rigs)
        data["transfer"] = transfer.trial(rigs)
        data["risk"] = risk.evaluate(rigs, raw)
        data["mocap"] = {k: capture_check.audit(r) for k, r in rigs.items()}
        say("held-out cases, collisions, capture")
        write(report, outputable(data))
    study = read(report)
    require(
        study["risk"]["labels_hash"] == key(raw) and study["inputs"] == sha(HERE / "inputs.json"),
        "invalid input data",
    )
    print("REPORT", sha(report), flush=True)
    (args.out / "brief.txt").write_text(brief(study), encoding="utf-8", newline="\n")
    if (HERE / "viewer.py").is_file() and (HERE / "viewer.html").is_file():
        import viewer

        viewer.build(rigs, before, study, raw, args.out)
    say("DONE")


if __name__ == "__main__":
    main()
