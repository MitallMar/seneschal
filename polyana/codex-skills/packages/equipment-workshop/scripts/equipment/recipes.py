"""Frozen families and bounded variants. DI aliases are resolved by the live catalogue."""

from .axes import Axe
from .common import HERE, numeric, read, require
from .hammers import Hammer
from .mount import LEAVES
from .pilot import design

FAMILIES = {k: read(HERE / (k + ".json")) for k in ("E31", "E05")}
MODELS = {"E31": Hammer, "E05": Axe}
ARM = {"DI-0107@pilot01": "pilot01", "DI-0107@fit02": "fit02"}


def tools():
    for family, data in FAMILIES.items():
        for slug, item in data["items"].items():
            values = dict(item)
            ref = values.pop("ref")
            recipe = {**data["common"], **values, "slug": slug}
            limits = {**data["limits"], **data.get("ranges", {}).get(recipe["shape"], {})}
            yield ref, family, recipe, {k: v for k, v in limits.items() if k in recipe}


def select(ref, catalog):
    if "/" in ref:
        for code, family, r, bounds in tools():
            if ref == family + "/" + r["slug"]:
                return None, family, r, bounds
        raise ValueError("unknown local recipe " + ref)
    ref, _ = catalog.resolve(ref)
    if ref in ARM:
        return ref, ARM[ref], None, {}
    for code, family, r, bounds in tools():
        if ref == code:
            return code, family, r, bounds
    raise ValueError("unsupported equipment version " + ref)


def variant(r, limits, options):
    r = dict(r)
    seen = set()
    for arg in options:
        k, sep, v = arg.partition("=")
        require(sep and k in limits and k not in seen, "unknown or duplicate option " + k)
        seen.add(k)
        r[k] = int(v) if k == "turns" else float(v)
    for k, (lo, hi) in limits.items():
        numeric(r[k], k, lo, hi, integer=k == "turns")
    if r["shape"] == "svod":
        require(r["span"] / 2 + 24 < r["half"] - 22 and r["span"] * 0.29 > 22, "span does not fit")
    return r


def restore(catalog, ref, family, r, body, wide):
    prefix = ""
    rig = None
    if family in MODELS:
        require(body is None and not wide, "body and wide are for E18")
    else:
        if family == "pilot01":
            require(not wide, "wide requires fit02")
            rig, bind = catalog.rig("DI-0043" if body is None else body)
            if bind["body"] != "human_m":
                prefix = bind["body"] + "_"
        else:
            rig, bind = catalog.rig("DI-0045" if body is None else body)
            require(
                rig == "DI-0045@rig01", "frozen fit02 is for DI-0045 only. Use fit to recalculate"
            )
            if wide:
                prefix = "wide_"
    if ref:
        locked = read(catalog.file(ref, prefix + "recipe"))
        if family in MODELS:
            require(all(locked[k] == v for k, v in r.items()), "family and DI recipe differ")
        else:
            require(
                locked["donor"] == LEAVES["donor"] and locked["profile"]["name"] == bind["body"],
                "wrong trophy or body",
            )
            r = {
                k: v
                for k, v in locked.items()
                if k not in ("checks", "parts", "parts_lod", "shells")
            }
    return r, prefix, rig


def pattern(profile):
    from .hound import DEFAULT

    return {
        "slug": "hound02",
        "title": "Гончая",
        "tier": 1,
        "shape": "hound",
        "profile": profile,
        "design": {**DEFAULT, "recess": 0.0},
        "donor": LEAVES["donor"],
        "anchors_mm": {"wrist": [0, 0, 0], "elbow": [0, 0, profile["arm"]]},
    }


def assemble(family, r, low):
    if family in MODELS:
        obj = MODELS[family](r, low)
        return obj, obj.build()
    if family == "pilot01":
        obj = design(r["profile"], low)
        return obj, obj.program()
    if family == "fit02":
        from .hound import Hound as model
    elif family == "auto":
        from .automatic import Automatic as model
    else:
        raise ValueError("no builder for " + family)
    obj = model(r["profile"], low, r["design"])
    return obj, obj.make()
