"""Bounded subprocesses, paired Sculta output and optional Blender pass."""

import json
import struct
import subprocess
import time

from .common import BLENDER, HERE, SUFFIXES, read, require, save, sha
from .tooling import select
from .recipes import MODELS, assemble


def sculta(scene, names, out, key, exe):
    source = out / (key + ".sculta")
    mesh = out / (key + ".glb")
    source.write_text(scene, encoding="utf-8", newline="\n")
    cmd = [exe, "eval", "--strict", "--scene", "--no-fs", "--out", mesh, source]
    result = subprocess.run(cmd, capture_output=True, timeout=120, check=False)
    require(result.returncode == 0, (result.stderr + result.stdout).decode("utf8", "replace")[:800])
    data = mesh.read_bytes()
    sig, ver, n, size, kind = struct.unpack_from("<4sIII4s", data)
    require((sig, ver, n, kind) == (b"glTF", 2, len(data), b"JSON"), "bad Sculta GLB")
    doc = json.loads(data[20 : 20 + size])
    stats = {node["name"]: node["extras"]["sculta"] for node in doc["nodes"]}
    require(
        len(doc["nodes"]) == len(names) and set(names) == set(stats), "missing or duplicate parts"
    )
    bad = [
        k
        for k, t in stats.items()
        if not (
            t["watertight"]
            and not t["non_manifold_edges"]
            and t["components"] == 1
            and t["tris"] > 0
        )
    ]
    require(not bad, "invalid parts " + str(bad))
    return {
        "source": sha(source),
        "glb": sha(mesh),
        "parts": len(stats),
        "triangles": sum(t["tris"] for t in stats.values()),
    }


class Pipeline:
    def __init__(self, cli=None, blender=BLENDER, *, repo=None):
        from .delivery import revision

        self.repo = repo
        self.source = revision(repo=repo)
        self.tool = cli if hasattr(cli, "passport") else select(repo=repo, override=cli)
        self.cli = self.tool.path
        self.blender = blender
        self.seconds = {}
        self.started = time.perf_counter()

    def stage(self, tag, fn, *args):
        start = time.perf_counter()
        try:
            return fn(*args)
        finally:
            self.seconds[tag] = round(self.seconds.get(tag, 0) + time.perf_counter() - start, 5)

    def blender_job(self, job, path, family):
        log = path / (job + ".log")
        cmd = [
            self.blender,
            "-b",
            "-t",
            "2",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "--python",
            HERE / "backend.py",
            "--",
            job,
            path,
            family,
        ]
        with log.open("xb") as file:
            p = self.stage(job, run_logged, cmd, file)
        text = log.read_text("utf8", errors="replace")
        if p.returncode or "WORKSHOP_OK " + job not in text:
            raise RuntimeError(f"{job} failed, see {log}\n" + text[-900:])

    def generate(self, path, family, recipe):
        self.tool.verify()
        version = subprocess.check_output([self.cli, "--version"], timeout=20).decode().strip()
        require(version == "sculta " + self.tool.version, "unexpected Sculta: " + version)
        self.sculta_version = version
        save(path / "tool.json", self.tool.passport())
        recipe = dict(recipe)
        stats = {}
        books = {}
        for s in SUFFIXES:
            key = "raw" + s
            if family == "kit":
                from .parts import compose

                obj = self.stage("assembly", compose, recipe, bool(s))
                books[key] = obj.book
                scene = obj.program()
            else:
                obj, scene = self.stage("assembly", assemble, family, recipe, bool(s))
            self.tool.verify()
            stats[key] = self.stage("sculta", sculta, scene, obj.parts, path, key, self.cli)
            if family in MODELS:
                recipe["anchors_mm"] = obj.anchors
                recipe["tool"] = version.capitalize()
                recipe["axes"] = "mm X strike / Z handle / front -Y ; GLB m Y up"
            elif family != "kit":
                stats[key].pop("parts")
                recipe["parts" + s] = obj.book
                recipe["shells"] = obj.shells
                books[key] = obj.book
        if books:
            save(path / "parts.json", books)
        recipe["checks"] = stats
        save(path / "recipe.json", recipe)
        return stats

    def finish(self, path, family, catalog=None, ref=None, wide=False):
        if family in ("auto", "fit02", "pilot01"):
            member = "trophy02/horn.npz" if family == "pilot01" else "data/horn.npz"
            (path / "horn.npz").write_bytes(catalog.data(ref, member))
        for job in ("finish", "reopen", "icons"):
            self.blender_job(job, path, family)
        if family == "fit02" and not wide:
            self.stage("drive", controls, path, catalog, ref)

    def report(self, path, catalog, **fields):
        from .delivery import revision

        require(revision(repo=self.repo) == self.source, "workshop code changed during build")
        self.tool.verify()
        if not (path / "tool.json").exists():
            save(path / "tool.json", self.tool.passport())
        require(read(path / "tool.json") == self.tool.passport(), "tool passport changed")
        files = {
            p.relative_to(path).as_posix(): sha(p)
            for p in path.rglob("*")
            if p.is_file() and p.suffix.lower() not in (".log", ".npz")
        }
        summary = dict(
            fields,
            sculta=getattr(self, "sculta_version", None),
            tool=self.tool.passport(),
            inputs=catalog.inputs if catalog else {},
            files=files,
            source_sha256=self.source,
            seconds={**self.seconds, "total": round(time.perf_counter() - self.started, 4)},
        )
        save(path / "report.json", summary)
        return summary


def run_logged(cmd, file):
    return subprocess.run(
        cmd,
        stdout=file,
        stderr=subprocess.STDOUT,
        timeout=1200,
        check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def controls(path, catalog, ref):
    from .drive import write

    drive = path / "drive"
    drive.mkdir()
    for s in SUFFIXES:
        for finish in ("steel", "special"):
            name = finish + s + ".glb"
            write(path / "coat" / name, path / ("raw" + s + ".glb"), drive / name)
    for key in ("weights", "plain"):
        catalog.copy(ref, key, drive / ("straps.json" if key == "weights" else "plain.json"))
