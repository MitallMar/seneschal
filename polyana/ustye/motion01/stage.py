"""Only copies from known exports into a NEW local snapshot. No editors."""

import hashlib
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = Path("C:/Polyana/_work/Ustye/Motion01")
DOLYA = Path("C:/Polyana/Dolya")
ORC = DOLYA / "art/Outfit01/v01"
DOG = DOLYA / "research/Roll01/Spring"
CRAB = DOLYA / "qa/MoCap04"
RIGS = (
    HERE.parents[1]
    / "codex-skills/packages/equipment-workshop/scripts/equipment/items.json"
)
INPUTS = {
    "orc": (
        ORC,
        [
            "checks/contacts.json",
            *[f"room/orc_m/{x}" for x in ["detail.glb", "lod.glb", "fit.json"]],
        ],
    ),
    "dog": (
        DOG,
        [
            "Hound.glb",
            "export.json",
            "spring.json",
            "motion.json",
            "godot.json",
            "blender.json",
            "body.json",
        ],
    ),
    "crab": (
        CRAB,
        [
            "metrics/RESULTS.csv",
            "metrics/grip.json",
            *[
                f"metrics/traces/{x}_F03_F03_Snatch.npz"
                for x in ("capture", "shape", "original")
            ],
        ],
    ),
}


def require(cond, why):
    if not cond:
        raise ValueError(why)


def digest(f):
    with f.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def js(f):
    return json.loads(f.read_bytes())


def inside(root, path):
    p = root / path
    require(
        root.resolve() == root
        and p.resolve() == p
        and p.is_relative_to(root)
        and ".." not in p.parts,
        "Проверьте путь без перенаправлений",
    )
    return p


def label(name):
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,40}", name), "Имя снимка")
    return name


def files():
    for k, (src, names) in INPUTS.items():
        for n in names:
            yield k + "/" + n, src / n
    yield "rigs.json", RIGS
    yield "limits.json", HERE.parent / "roll01/body.json"


def stage(name, orc_only=False):
    folder = inside(LAB, Path("inputs") / label(name))
    sources = dict(files())
    if orc_only:
        sources = {
            k: v for k, v in sources.items() if k.startswith("orc/") or k == "rigs.json"
        }
    before = {k: digest(f) for k, f in sources.items()}
    folder.mkdir(parents=True, exist_ok=False)
    for k, f in sources.items():
        dst = inside(folder, k)
        dst.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(f, dst)
        require(digest(dst) == before[k] == digest(f), k)
    (folder / "manifest.json").write_text(json.dumps(before, indent=2), encoding="utf8")
    print(folder)


def verify(folder, full=True):
    manifest = js(inside(folder, "manifest.json"))
    needed = {k for k, _ in files() if full or k.startswith("orc/") or k == "rigs.json"}
    require(
        needed <= set(manifest) <= set(dict(files())),
        "Неполный или неизвестный список входов",
    )
    manifest = {k: manifest[k] for k in needed}
    for k, h in manifest.items():
        require(digest(inside(folder, k)) == h, "Изменена копия " + k)
    # These sidecar summaries have no embedded hash of the underlying motion.
    # Require the verified release as a unit until the upstream formats carry provenance.
    if full:
        for profile, expected in [
            ("dog", "0e27b072171d09cafaf7bd447fb58cc22e463fcc511d8bf3d7b5bad2e4241b13"),
            (
                "crab",
                "daa4a6280428e1a69fbc01be6e6d4cadc497c6812bfb3740eafffe62cb6765ca",
            ),
        ]:
            bundle = {
                k: v
                for k, v in manifest.items()
                if k.startswith(profile + "/")
                or (profile == "dog" and k == "limits.json")
            }
            require(
                hashlib.sha256(json.dumps(bundle, sort_keys=True).encode()).hexdigest()
                == expected,
                "Новый комплект " + profile + " требует сверки сводок и трасс",
            )
    return manifest


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser()
    cli.add_argument("name")
    cli.add_argument("--orc-only", action="store_true")
    args = cli.parse_args()
    stage(args.name, args.orc_only)
