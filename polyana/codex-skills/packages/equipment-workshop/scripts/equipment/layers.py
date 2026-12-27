"""Combine sampled exterior profiles. This is not a cloth or collision solver."""

import hashlib
import json

from .common import keys, numeric, require
from .parts import support

BASICS = {"underwear", "shirt", "trousers"}
LINING = {"padding", "underarmour", "lining"}


def stack(request):
    """Same local frame, z stations and azimuth columns for every absolute radius."""
    keys(request, ("body", "surface", "layers"))
    raw = request["surface"]
    keys(raw, ("stations", "radii"))
    profile = support(raw)
    require(isinstance(request["body"], str) and request["body"].strip(), "body ID required")
    require(isinstance(request["layers"], list), "expected layers array")
    result = [row[:] for row in profile["radii"]]
    owners = [["body"] * len(row) for row in result]
    solids = []
    visible = []
    for layer in request["layers"]:
        keys(layer, ("id", "kind"), ("outer", "includes"))
        name = layer["id"]
        kind = layer["kind"]
        require(
            isinstance(name, str) and name and name != "body" and name not in visible,
            "duplicate or empty layer ID",
        )
        visible.append(name)
        if kind in BASICS:
            keys(layer, ("id", "kind"))
            continue
        require(
            kind in ("armour", "gear"), "padding and lining belong inside a single armour block"
        )
        keys(layer, ("id", "kind", "outer"), ("includes",) if kind == "armour" else ())
        includes = layer.get("includes", [])
        require(
            isinstance(includes, list)
            and all(k in LINING for k in includes)
            and len(set(includes)) == len(includes),
            "invalid armour component",
        )
        grid = layer["outer"]
        require(isinstance(grid, list) and len(grid) == len(result), "station count differs")
        used = False
        for i, row in enumerate(grid):
            require(isinstance(row, list) and len(row) == len(result[i]), "angle count differs")
            for j, r in enumerate(row):
                if r is None:
                    continue
                numeric(r, f"{name} exterior [{i},{j}]", result[i][j], 1000)
                result[i][j] = r
                owners[i][j] = name
                used = True
        require(used, "empty coverage " + name)
        solids.append(name)
    final = {"stations": profile["stations"], "radii": result}
    basis = [request["body"], raw, [l for l in request["layers"] if l["kind"] not in BASICS]]
    key = hashlib.sha256(
        json.dumps(basis, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    pairs = [[a, b] for i, a in enumerate(["body"] + solids) for b in solids[i:]]
    return {
        "surface": final,
        "owners": owners,
        "surface_key": key,
        "visible": visible,
        "motion_pairs_pending": pairs,
        "scope": "sampled envelope only",
    }
