"""Assemble an offline review folder from verified candidates. Never edit inputs."""

import argparse
import shutil
from pathlib import Path

from morph import HERE, PROFILE, read, require, sha


def copy_checked(src, dst):
    if not dst.exists():
        shutil.copyfile(src, dst)
    require(sha(src) == sha(dst), "changed destination " + str(dst))


def add_form(path, kind, dest):
    evidence = read(path / "export.json")
    verified = read(path / "godot/checked.json")
    require("recover" in verified["proof"] and (path / "blender/checked.json").is_file(), "verification")
    for f, expected in evidence["sha256"].items():
        require(sha(path / f) == expected, "mismatched export")
    target = dest / kind
    target.mkdir(exist_ok=True, parents=True)
    for name in (kind + ".glb", "motion.json", "body.json", "audit.json", "export.json"):
        copy_checked(path / name, target / name)
    for name in ("model.js", "keys.js"):
        copy_checked(path / "studio" / name, target / name)
    for app in ("godot", "blender"):
        copy_checked(path / app / "checked.json", target / (app + ".json"))
    movie = path / (kind + ".mp4")
    if movie.exists():
        copy_checked(movie, dest / movie.name)


def ui(dest):
    for name in ["index.html", "render.js", "player.js", "style.css", "catalog.js"]:
        copy_checked(HERE / name, dest / name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("dest", type=Path)
    for key in PROFILE["forms"]:
        cli.add_argument("--" + key, type=Path, required=True)
    args = cli.parse_args()
    args.dest.mkdir(parents=True)
    for key in PROFILE["forms"]:
        add_form(getattr(args, key), key, args.dest)
    ui(args.dest)
