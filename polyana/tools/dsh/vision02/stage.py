"""Reproduce the 1.2.1 test candidate only in a fresh directory, without installation."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

source = Path(__file__).resolve().parent
manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
work = Path(sys.argv[2]).resolve()
work.mkdir(exist_ok=False)
target = work / "final"
patch = source / manifest["patch"]


def verify(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Unexpected SHA-256, stop before running any code")


verify(patch.read_bytes(), manifest["patch_sha256"])
with zipfile.ZipFile(sys.argv[1]) as archive:
    for rel, expected in manifest["base_sha256"].items():
        path = target / "clean-base" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        data = archive.read("source/" + rel)
        verify(data, expected)
        path.write_bytes(data)
    for name in ("checkpoint-hashes.json", "tests/fixtures/pixel.jpg"):
        archive.extract(name, work / "checkpoint")
for folder in ("project", "bin", "plugin"):
    shutil.copytree(target / "clean-base" / folder, target / folder)
for flags in (["--check"], []):
    subprocess.run(["git", "-c", "core.autocrlf=false", "apply", *flags, str(patch)],
                   cwd=target, env={**os.environ, "GIT_CEILING_DIRECTORIES": str(work)}, check=True)
for rel, expected in manifest["overlay_sha256"].items():
    verify((target / rel).read_bytes(), expected)
shutil.copytree(source / "tests", target / "tests")
print("Verified candidate in", target)
