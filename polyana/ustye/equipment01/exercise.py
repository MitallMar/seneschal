"""Exercise the public CLI from a trusted checkout. Nothing is written to the DI tree."""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CLI = ROOT / "polyana/codex-skills/packages/equipment-workshop/scripts/workshop.py"
# Explicit selections, independent of the builder tables.
FROZEN = [
    ("DI-0094@v01",),
    ("E31-barrel@v01",),
    ("E31-ledge@v01",),
    ("DI-0097@v01",),
    ("E31-svod@v02",),
    ("E31-fork@v01",),
    ("DI-0099@v01",),
    ("E05-ples@v01",),
    ("DI-0105@v01",),
    ("E05-rasklin@v01",),
    ("DI-0107@fit02",),
    ("E18-hound@fit02", "--wide"),
    *(("DI-0107@pilot01", "--body", f"DI-{i:04d}@rig01") for i in range(43, 49)),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=["frozen", "fit"])
    parser.add_argument("out", type=Path)
    parser.add_argument("--cli", type=Path, default=CLI)
    args = parser.parse_args()
    base = args.out.resolve()
    base.mkdir(exist_ok=False, parents=True)
    jobs = (
        [("build", str(i), item, opts) for i, (item, *opts) in enumerate(FROZEN)]
        if args.task == "frozen"
        else [("fit", str(i), "DI-0107@fit02", [f"DI-{i:04d}"]) for i in (45, 48, 43, 44, 46, 47)]
    )
    for cmd, key, item, options in jobs:
        path = base / key
        inputs = [item, path, *options] if cmd == "build" else [item, *options, path]
        started = time.monotonic()
        with (base / (key + ".txt")).open("xb") as log:
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-X",
                    "utf8",
                    args.cli,
                    "--repo",
                    ROOT,
                    cmd,
                    *inputs,
                    "--finish",
                ],
                cwd=base,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=False,
                timeout=1800,
            )
        if result.returncode:
            raise SystemExit(f"failed: see {base}/{key}.txt")
        report = json.loads((path / "report.json").read_text("utf-8"))
        print(
            key,
            report["item"],
            report.get("body"),
            report.get("selected", ""),
            round(time.monotonic() - started, 2),
            flush=True,
        )


if __name__ == "__main__":
    main()
