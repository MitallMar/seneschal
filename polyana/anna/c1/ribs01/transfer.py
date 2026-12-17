"""Assemble a new content-only project directly from verified files. No overwrites."""

import hashlib, json, shutil
from pathlib import Path

w = Path("C:/Polyana/_work/Anna_Ribs01")


def snap(name):
    data = json.loads((w / (name + ".json")).read_text())
    return Path(data["source"]), data["sha256"]


src, old = snap("source")
stage, new = snap("persist")
target = src.parent / "UE59_FigureW"
assert src.name == "UE59_FigureT" and stage == w / "Copy" and not target.exists()
changes = {
    "Content/Anna/Figure/ABP_Anna_T.uasset",
    "Content/MetaHumans/Common/Female/Medium/NormalWeight/Body/metahuman_base_skel.uasset",
    "Content/MetaHumans/MHC_Anna_C1_Full/Body/SKM_MHC_Anna_C1_Full_BodyMesh.uasset",
}
assert {
    k
    for k in set(old) | set(new)
    if k.startswith("Content/") and old.get(k) != new.get(k)
} == changes


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


files = {}
for key in sorted(set(old) | changes):
    root, hashes = (stage, new) if key in changes else (src, old)
    p = root / key
    assert (
        p.resolve().is_relative_to(root)
        and p.stat().st_nlink == 1
        and digest(p) == hashes[key]
    )
    if key in changes:
        content = p.read_bytes()
        for tag in ("AnnaLab", "Anna_T01", "Anna_Ribs01", "AnnaProportions"):
            assert tag.encode() not in content and tag.encode("utf-16le") not in content
    files[key] = (p, hashes[key])
target.mkdir()
for key, (p, h) in files.items():
    dst = target / key
    dst.parent.mkdir(exist_ok=True, parents=True)
    with p.open("rb") as f, dst.open("xb") as g:
        shutil.copyfileobj(f, g)
    assert not dst.samefile(p) and digest(dst) == h
print("FIGURE content-only target", len(files), target)
