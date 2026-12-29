"""Мастерская снаряжения. Build only in new folders. The DI registry stays read-only."""

import argparse
import json
import subprocess
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from equipment.catalog import Catalog
from equipment.common import BLENDER, HERE, fresh, read, require, save
from equipment.compare import build
from equipment.delivery import pack, verify
from equipment.parts import STOCK, compose, lookup
from equipment.pipeline import Pipeline
from equipment.recipes import ARM, tools
from equipment.tooling import select


def compiler(args):
    """Keep the original exporter for exact DI replays."""
    replay = args.action == "build" and "/" not in args.item and not args.options
    return select("di" if replay else "current", repo=args.repo,
                  override=args.sculta, passport=args.tool_passport)


def parser():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument(
        "--repo",
        type=Path,
        help="trusted Seneschal checkout, otherwise current directory",
    )
    p.add_argument("--art", type=Path, help="local DI art tree")
    compiler_choice = p.add_mutually_exclusive_group()
    compiler_choice.add_argument("--sculta", type=Path, help="use a verified copy for this run")
    compiler_choice.add_argument("--tool-passport", type=Path, help="repeat a saved tool.json")
    p.add_argument("--blender", type=Path, default=BLENDER)
    subs = p.add_subparsers(dest="action", required=True)

    def command(key, help):
        return subs.add_parser(key, help=help, allow_abbrev=False)

    command("recipes", "list local recipes, DI targets, dimensions and ranges")
    a = command("parts", "show available part IDs or one specification")
    a.add_argument("id", nargs="?")
    a = command("item", "check gear coverage or show a roster code or pinned DI record")
    a.add_argument("id", nargs="?")
    a.add_argument("--list", action="store_true", help="include all roster codes")
    a.add_argument("--verify", action="store_true", help="read and check selected asset files")
    a = command(
        "draft",
        "print an empty roster entry or validate the slots of a new DI revision",
    )
    a.add_argument("code")
    a.add_argument("ref", nargs="?")
    a = command("outfit", "build the Pass Watch neutral pattern and an individual fitting")
    a.add_argument("body", help="pinned DI-0043–0048@rig01")
    a.add_argument("out", type=Path)
    a.add_argument("--size", choices=["E31", "E31B", "E31C"], help="calibrated hammer size")
    a = command("watch", "recheck exported EQ14 guides, symmetry and Rig01 leg limits")
    a.add_argument("body", help="DI-0043–0048@rig01")
    a = command("compare", "compare packed GLBs by component, using local paths or DI slots")
    a.add_argument("before")
    a.add_argument("after")
    a = command("recheck", "get check keys or compare two outfit descriptions")
    a.add_argument("before", type=Path)
    a.add_argument("after", type=Path, nargs="?")
    a.add_argument("--evidence", type=Path, help="previous check receipts")
    a = command("overlap", "bind one hidden-overlap decision to a measured contact and outfit")
    a.add_argument("outfit", type=Path)
    a.add_argument("hit", type=Path)
    a.add_argument("--decision", type=Path)
    a = command("layers", "combine absolute exterior samples and list outstanding motion pairs")
    a.add_argument("input", type=Path)
    a = command(
        "motion",
        "measure rig anchors and locate extrema in each clip without making gear",
    )
    a.add_argument("body")
    a.add_argument("region", choices=("lower", "arm"))
    a = command("build", "rebuild a frozen DI version, alias or a local family/slug")
    a.add_argument("item")
    a.add_argument("out", type=Path)
    a.add_argument("--body", help="pilot01 size. Only the orc is available for frozen fit02")
    a.add_argument("--wide", action="store_true", help="wide fit02 cut")
    a.add_argument("--set", dest="options", action="append", default=[], metavar="KEY=VALUE")
    a.add_argument(
        "--audit",
        action="store_true",
        help="check connectivity and geometry in Blender",
    )
    a = command(
        "kit",
        "compose stock groups on a supplied surface. Includes Blender contact audit",
    )
    a.add_argument("recipe", help="path to JSON, or bench for the stock test")
    a.add_argument("out", type=Path)
    a = command("fit", "recalculate E18 fit02 on an exposed Rig01 forearm and test motion")
    a.add_argument("item")
    a.add_argument("body")
    a.add_argument("out", type=Path)
    for k in ("kit", "fit", "build"):
        subs.choices[k].add_argument(
            "--finish",
            action="store_true",
            help="audit, UV, maps, master, GLBs, icons and reimport",
        )
    a = command("verify", "check hashes of a completed run against its local report")
    a.add_argument("out", type=Path)
    from equipment.review import GODOT

    a = command(
        "stage",
        "load finished GLBs in a new Godot 4.8 project, optionally capture pictures",
    )
    a.add_argument("source", type=Path)
    a.add_argument("out", type=Path)
    a.add_argument("--godot", type=Path, default=GODOT)
    a.add_argument("--capture", action="store_true")
    a.add_argument("--clip", default="Bend")
    a.add_argument("--frame", type=int, default=60)
    a.add_argument("--field", type=float, help="fixed vertical field in metres for isolated models")
    a = command("pack", "archive code, recipes and receipts separately from heavy outputs")
    a.add_argument("out", type=Path)
    a.add_argument("zip", type=Path)
    return p


def run(a):
    if a.action == "outfit":
        from equipment.records import BOOK

        c = Catalog(a.repo, a.art)
        require(a.body in BOOK["rig01"].values(), "pin an available Rig01 body")
        name = c.rig(a.body)[1]["body"]
        require(
            not a.size or a.size == "E31" or name == "orc_m", "no grip calibration for this size"
        )
        script = c.root / "polyana/ustye/outfit01/run.py"
        require(script.is_file(), "missing trusted outfit01 sources")
        cmd = [sys.executable, "-B", "-X", "utf8", script, a.out.absolute(), name, "--art", c.art]
        if a.size:
            cmd += ["--size", a.size]
        p = subprocess.run(
            cmd, cwd=c.root, capture_output=True, encoding="utf-8", check=False, timeout=420
        )
        require(p.returncode == 0 and "PASS_OK" in p.stdout, (p.stderr + p.stdout)[-800:])
        fit = read(a.out / name / "fit.json")
        return {
            "body": a.body,
            "hammer": fit["battle"]["E31"]["tool"],
            "folder": str(a.out / name),
            "files": {k: r["sha256"] for k, r in fit["meshes"].items()},
        }
    if a.action == "draft":
        from equipment.records import draft

        return draft(Catalog(a.repo, a.art), a.code, a.ref)
    if a.action == "item":
        from equipment.records import query

        require(not (a.id and a.list), "use --list without an item ID")
        return query(Catalog(a.repo, a.art), a.id, verify=a.verify, listing=a.list)
    if a.action == "watch":
        from equipment.watch_profile import inspect

        return inspect(Catalog(a.repo, a.art), a.body)
    if a.action in ("compare", "recheck", "overlap"):
        from equipment.outfit import build as check_keys
        from equipment.outfit import capture, overlap, recheck
        from equipment.signatures import asset, compare

        cache = None

        class LazyCatalog:
            def file(self, ref, slot):
                nonlocal cache
                if cache is None:
                    cache = Catalog(a.repo, a.art)
                return cache.file(ref, slot)

        source = LazyCatalog()

        def outfit(path):
            return capture(read(path), source, path.parent)

        if a.action == "compare":
            return compare(asset(a.before, source), asset(a.after, source))
        if a.action == "overlap":
            return overlap(
                outfit(a.outfit),
                read(a.hit),
                read(a.decision) if a.decision else None,
                source,
                a.decision.parent if a.decision else None,
            )
        first = outfit(a.before)
        if a.after is None:
            require(a.evidence is None, "evidence requires a second outfit")
            return check_keys(first)
        return recheck(
            first,
            outfit(a.after),
            read(a.evidence) if a.evidence else None,
            source,
            a.evidence.parent if a.evidence else None,
        )
    if a.action == "recipes":
        return {
            "tools": [
                {"local": f + "/" + r["slug"], "di": ref, "defaults": r, "limits": b}
                for ref, f, r, b in tools()
            ],
            "bracer": ARM,
        }
    if a.action == "parts":
        return lookup(a.id) if a.id else list(STOCK)
    if a.action == "layers":
        from equipment.layers import stack

        return stack(read(a.input))
    if a.action == "motion":
        from equipment.motion import describe

        return describe(Catalog(a.repo, a.art), a.body, a.region)
    if a.action == "pack":
        return pack(a.out, a.zip, repo=a.repo)
    if a.action == "verify":
        record = verify(a.out)
        return {
            "checked": len(record["files"]),
            "source_sha256": record["source_sha256"],
        }
    def catalog():
        return Catalog(a.repo, a.art)

    if a.action == "stage":
        from equipment.review import stage

        require(a.field is None or 0.01 <= a.field <= 100, "invalid camera field")
        return stage(
            a.source,
            a.out,
            catalog=catalog,
            engine=a.godot,
            capture=a.capture,
            clip=a.clip,
            frame=a.frame,
            field=a.field,
        )
    pipe = Pipeline(compiler(a), a.blender, repo=a.repo)
    if a.action == "kit":
        data = read(HERE / "bench.json" if a.recipe == "bench" else a.recipe)
        compose(data, False)
        folder = fresh(a.out)
        save(folder / "input.json", data)
        pipe.generate(folder, "kit", data)
        pipe.blender_job("audit", folder, "kit")
        if a.finish:
            pipe.finish(folder, "kit")
        result = pipe.report(
            folder,
            None,
            groups=len(data["groups"]),
            geometry_audit=True,
            finished=a.finish,
        )
    elif a.action == "build":
        result = build(
            None if "/" in a.item else catalog(),
            pipe,
            a.item,
            a.out,
            body=a.body,
            wide=a.wide,
            options=a.options,
            finish=a.finish,
            audit=a.audit,
        )
    elif a.action == "fit":
        from equipment.fitting import fit

        result = fit(catalog(), pipe, a.item, a.body, a.out, a.finish)
    else:
        raise ValueError(a.action)
    return dict(
        report=str(a.out / "report.json"),
        **{k: v for k, v in result.items() if k not in ("inputs", "files", "source_sha256")},
    )


def main():
    if sys.argv[1:2] == ["stock"]:
        # Always use the project's ledger, including when invoked from an installed skill.
        from equipment.catalog import project

        script = project() / "polyana/codex-skills/packages/equipment-workshop/scripts/workshop.py"
        if script.resolve() != Path(__file__).resolve():
            return subprocess.call([sys.executable, "-B", "-X", "utf8", script, *sys.argv[1:]])

        from equipment.stock.cli import run as stock_command

        del sys.argv[1]
        return stock_command()
    if sys.argv[1:2] == ["shields"]:
        from equipment.catalog import project

        script = project() / "polyana/ustye/workshop04/shields.py"
        if not script.is_file():
            raise SystemExit("Run shields from the Seneschal checkout")
        raise SystemExit(subprocess.call([sys.executable, "-B", "-X", "utf8", script, *sys.argv[2:]]))
    if sys.argv[1:2] == ["series"]:
        from equipment.catalog import project

        script = project() / "polyana/ustye/workshop02/batch.py"
        if not script.is_file():
            raise SystemExit("Run series from the Seneschal checkout")
        raise SystemExit(subprocess.call([sys.executable, "-B", "-X", "utf8", script, *sys.argv[2:]]))
    a = parser().parse_args()
    try:
        require(__debug__, "run without -O")
        print(json.dumps(run(a), ensure_ascii=False, allow_nan=False, indent=2))
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        OSError,
        RuntimeError,
        ImportError,
        zipfile.BadZipFile,
        AssertionError,
        subprocess.SubprocessError,
    ) as error:
        print("WORKSHOP_ERROR", type(error).__name__, str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
