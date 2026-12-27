"""Frozen DI comparison. PNG ancillary chunks and Blender session data vary."""

from .common import SUFFIXES, read, require, sha
from .recipes import MODELS


def changed_pixels(delta, threshold=1):
    """Count once per pixel, including RGB under zero alpha."""
    from functools import reduce

    from PIL import ImageChops

    return sum(reduce(ImageChops.lighter, delta.split()).histogram()[threshold:])


def pixels(old, new):
    from PIL import Image, ImageChops

    with Image.open(old) as a, Image.open(new) as b:
        require(a.size == b.size, "icon resolution changed")
        delta = ImageChops.difference(a.convert("RGBA"), b.convert("RGBA"))
        peaks = [p[1] for p in delta.getextrema()]
        return {"max_rgba": peaks, "different_pixels": changed_pixels(delta)}


def compare(path, catalog, ref, family, prefix, finish):
    results = {}

    def match(slot, file):
        before = catalog.file(ref, prefix + slot)
        now = path / file
        if sha(before) == sha(now):
            results[slot] = "sha256"
        elif now.suffix == ".png":
            diff = pixels(before, now)
            # One code value of CPU denoising drift is visible in the fit02 fixture.
            require(
                max(diff["max_rgba"][:3]) <= (1 if family == "fit02" else 0)
                and diff["max_rgba"][3] == 0,
                f"{slot}: icon changed {diff}",
            )
            results[slot] = diff
        else:
            raise ValueError(f"{ref}/{prefix}{slot}: SHA-256 mismatch after rebuild")

    original = read(catalog.file(ref, prefix + "recipe"))
    current = read(path / "recipe.json")
    changed = [
        k for k in sorted(original.keys() | current.keys()) if original.get(k) != current.get(k)
    ]
    require(not changed, "recipe mismatch: " + str(changed))
    results["recipe"] = "json"
    for s in SUFFIXES:
        match("sculta" + s, "raw" + s + ".sculta")
        if family in MODELS:
            match("raw" + s, "raw" + s + ".glb")
        else:
            require(
                sha(path / ("raw" + s + ".glb")) == original["checks"]["raw" + s]["glb"],
                "raw mesh changed",
            )
            results["raw" + s] = "recipe_sha256"
    if not finish:
        return results
    slots = ("glb", "lod", "special", "special_lod")

    def meshes(base, keys):
        for slot, file in zip(keys, ("steel", "steel_lod", "special", "special_lod")):
            match(slot, base + "/" + file + ".glb")

    if family == "fit02":
        slots = (
            ("glb", "lod", "match", "match_lod")
            if prefix
            else ("rigid", "rigid_lod", "match", "match_lod")
        )
        if not prefix:
            meshes("drive", ("glb", "lod", "control", "control_lod"))
    elif family == "pilot01":
        slots = ("glb", "lod", "dark", "dark_lod")
    meshes("coat", slots)
    if family in MODELS or family == "pilot01":
        if not prefix:
            match("icon", "coat/steel.png")
        if family in MODELS:
            match("icon_special", "coat/special.png")
    else:
        match("icon", "coat/icon.png")
    return results


def build(catalog, pipe, ref, out, *, options=(), body=None, wide=False, finish=False, audit=False):
    from .common import fresh
    from .recipes import restore, select, variant

    code, family, r, bounds = select(ref, catalog)
    r, prefix, rig = restore(catalog, code, family, r, body, wide)
    if family in MODELS:
        r = variant(r, bounds, options)
    else:
        require(not options, "frozen E18 profile has no adjustable options")
    path = fresh(out)
    pipe.generate(path, family, r)
    if audit or finish:
        pipe.blender_job("audit", path, family)
    if finish:
        pipe.finish(path, family, catalog, code, wide)
    checks = {}
    if code and not options:
        checks = compare(path, catalog, code, family, prefix, finish)
    return pipe.report(
        path,
        catalog,
        item=code or ref,
        body=rig,
        prefix=prefix,
        variant=list(options),
        finished=finish,
        geometry_audit=audit or finish,
        comparison=checks,
    )
