"""Copy only the four reference blends. Reconstruct the two original edit plans."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
USTYE = HERE.parents[1] / "ustye"
ART = Path("C:/Polyana/Dolya/art")
FILES = {
    "turn-base": "HoundTurn01/v02/Hound.blend",
    "jump": "HoundTurn02/v02/Hound.blend",
    "run": "HoundRun01/v01/Hound.blend",
    "carrier": "Stride01/K02/K02.blend",
}
DIGESTS = {
    "turn-base": "e6ac610e4c5dcedb02f746ce16fd39421cc3bcae1332b03ac1505067723225bd",
    "jump": "5f276dbfad4cfcc27c36607f52e2de79a8f4d9fe07155d5d988d57996795fdb1",
    "run": "debeabbc0625b5b54e456d0c3ef33f89a746cd93792ea2ad5031a59276d49bea",
    "carrier": "e7e260d74d059f720b71410a5b058a080a9e3faf2462ee07452fa0b343d02d07",
}
PLANS = {
    "jump": (
        "turn-base",
        "protection.json",
        "96af0bd3e4efb4bfb1bad8c5ae3773c3d40136f428148818264443f1ba60fec2",
    ),
    "run": (
        "jump",
        "keys.json",
        "ac3e16234807fc9cf3bbce491f23d8e820dcead2c17bf941956bee87bc32681a",
    ),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    if path.exists():
        if read(path) != data:
            raise ValueError("conflict " + path.name)
        return
    with path.open("x", encoding="utf-8") as fp:
        json.dump(data, fp)


def prepare(src, out):
    src.mkdir(exist_ok=True, parents=True)
    out.mkdir(exist_ok=True, parents=True)
    manifest = {}
    for key, rel in FILES.items():
        p = ART / rel
        target = src / (key + ".blend")
        if sha(p) != DIGESTS[key]:
            raise ValueError("source changed " + key)
        if not target.exists():
            with p.open("rb") as original, target.open("xb") as copy:
                shutil.copyfileobj(original, copy)
        if (
            target.resolve() != target.absolute()
            or p.samefile(target)
            or sha(target) != DIGESTS[key]
        ):
            raise ValueError("copy differs " + key)
        manifest[key] = {"file": rel, "sha256": DIGESTS[key]}
    for key, (parent, filename, expected) in PLANS.items():
        data = read((ART / FILES[key]).with_name(filename))
        target = out / (key + "-plan.json")
        write(
            target,
            {"source_sha256": DIGESTS[parent], "rotations": data.get("changed", data)},
        )
        if sha(target) != expected:
            raise ValueError("plan changed " + key)
    write(out / "sources.json", manifest)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("copies", type=Path)
    cli.add_argument("results", type=Path)
    args = cli.parse_args()
    prepare(args.copies, args.results)
