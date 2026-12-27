"""Build check-specific input keys, never infer a pass from matching filenames."""

import itertools
import re

from .common import identifier, keys, numeric, require, sha
from .signatures import asset, components, digest

SCHEMA = "equipment.outfit/1"


def _known(value):
    if isinstance(value, dict):
        return bool(value) and all(_known(v) for v in value.values())
    if isinstance(value, (tuple, list)):
        return bool(value) and all(_known(v) for v in value)
    return value is not None and value != ""


def _text(x):
    return (
        isinstance(x, str) and x.strip() and x.strip().lower() not in ("unknown", "?")
    )


def _names(values):
    return (
        isinstance(values, list)
        and values
        and all(_text(v) for v in values)
        and len(values) == len(set(values))
    )


def _sha(value):
    return isinstance(value, str) and bool(re.fullmatch("[0-9a-f]{64}", value))


def capture(request, catalog=None, base=None):
    """Read inputs at capture time. None is unknown. 'none' is an explicit declaration."""
    keys(
        request,
        (
            "schema",
            "body",
            "bind",
            "pose",
            "sampling",
            "method",
            "views",
            "states",
            "items",
        ),
    )
    require(
        request["schema"] == SCHEMA
        and isinstance(request["items"], dict)
        and request["items"],
        "expected a non-empty equipment.outfit/1",
    )
    sample = request["sampling"]
    if sample is not None:
        keys(sample, ("clips", "hz", "rest"))
        require(
            _names(sample["clips"]) and type(sample["rest"]) is bool,
            "invalid sample grid",
        )
        numeric(sample["hz"], "frequency", 1, 10000)
    for k in ("views", "states"):
        require(request[k] is None or _names(request[k]), "invalid " + k)
    require(
        request["method"] is None or _text(request["method"]), "invalid method revision"
    )
    cache = {}

    def fetch(source, *, mesh=False, literal=()):
        if source is None or source in literal:
            return source
        require(_text(source), "expected a file or null")
        key = (source, mesh)
        if key not in cache:
            path = asset(source, catalog, base)
            cache[key] = components(path) if mesh else sha(path)
        return cache[key]

    body = fetch(request["body"], mesh=True)
    pose = body if request["pose"] == "source" else fetch(request["pose"], mesh=True)
    if body and pose:
        require(
            all(body[k] == pose[k] for k in ("shape", "deformation")),
            "pose must belong to this body and skin",
        )
    bind = fetch(request["bind"])
    items = {}
    for name, row in request["items"].items():
        identifier(name)
        require(name != "body", "reserved body ID")
        keys(
            row,
            (
                "ref",
                "sides",
                "detail",
                "lod",
                "mount",
                "guide",
                "outer",
                "on",
                "weights",
                "limits",
                "displacement",
            ),
        )
        require(
            _text(row["ref"]) and re.fullmatch(r"[\w.-]+@[\w.-]+", row["ref"]),
            "need a versioned item reference",
        )
        require(
            _names(row["sides"])
            and (set(row["sides"]) <= {".L", ".R"} or row["sides"] == ["center"]),
            "invalid sides",
        )
        require(row["on"] is None or _names(row["on"]), "invalid supports")
        items[name] = {
            "ref": row["ref"],
            "sides": sorted(row["sides"]),
            "on": row["on"],
            "detail": fetch(row["detail"], mesh=True),
            "lod": fetch(row["lod"], mesh=True),
            "mount": fetch(row["mount"]),
            "guide": fetch(row["guide"]),
            "outer": fetch(row["outer"], literal=("mesh",)),
            **{
                k: fetch(row[k], literal=("none",))
                for k in ("weights", "limits", "displacement")
            },
        }
    return {
        "body": body,
        "bind": bind,
        "pose": pose,
        "identity": [request["body"], request["bind"], request["pose"]],
        "items": items,
        **{k: request[k] for k in ("schema", "sampling", "method", "views", "states")},
    }


def build(snapshot):
    """All pairs by default. Propagate a changed support down every dependent layer."""
    body, pose, items = [snapshot[k] for k in ("body", "pose", "items")]
    checks = {}

    def add(name, **inputs):
        missing = [k for k, v in inputs.items() if not _known(v)]
        hashes = {k: digest(v) if _known(v) else None for k, v in inputs.items()}
        checks[name] = {
            "key": None if missing else digest([SCHEMA, name, hashes]),
            "unknown": missing,
            "inputs": hashes,
        }
        return checks[name]["key"]

    def surface(mesh):
        return [mesh[k] for k in ("shape", "deformation", "clips")] if mesh else None

    base = [surface(body), snapshot["bind"]]
    trajectory = [surface(pose), snapshot["sampling"]]
    mounts = {"body": base}
    motion = {"body": base}
    visible = {}
    restrictions = {}
    for name, item in sorted(items.items()):
        meshes = [item["detail"], item["lod"]]
        # A map can move vertices. Keep the whole material in the physical key then.
        field = "shape" if item["displacement"] == "none" else "file"
        shape = [m[field] if m else None for m in meshes]
        deformed = [surface(m) for m in meshes]
        form = add(
            "form/" + name,
            shape=shape,
            guide=item["guide"],
            displacement=item["displacement"],
            method=snapshot["method"],
        )
        motion[name] = [
            deformed,
            item["weights"],
            item["mount"],
            item["sides"],
            item["displacement"],
        ]
        # A strap that depends on a moving sleeve inherits its weights all the way up the stack.
        mounts[name] = [form, item["outer"], motion[name]]
        if item["limits"] != "none":
            restrictions[name] = item["limits"]
        visible[name] = [item["ref"], *[m["file"] if m else None for m in meshes]]
        add(
            "delivery/" + name,
            files=visible[name],
            guide=item["guide"],
            mount=item["mount"],
            weights=item["weights"],
            displacement=item["displacement"],
        )

    active = set()
    fitted = {"body": base}

    def fit(name):
        require(name in mounts, "unknown support " + name)
        require(name not in active, "cyclic supports: " + name)
        if name not in fitted:
            active.add(name)
            on = items[name]["on"]
            supports = [[s, fit(s)] for s in on] if on else None
            fitted[name] = add(
                "fit/" + name, body=base, construction=mounts[name], supports=supports
            )
            active.remove(name)
        return fitted[name]

    for name in sorted(items):
        fit(name)
    # A change in limits can affect the whole chain via a moving pelvis or hand.
    # An explicit 'none' applies only to the evaluated pose, never to the item's physiology.
    chain = add(
        "chain",
        body=base,
        trajectory=trajectory,
        limits=restrictions or "none",
        coupled_fit=fitted if restrictions else "none",
        method=snapshot["method"],
    )
    for name in sorted(items):
        add("motion/" + name, chain=chain, fit=fitted[name], skin=motion[name])
    pairs = list(itertools.combinations(["body", *sorted(items)], 2))
    pairs.extend((n, n) for n, i in sorted(items.items()) if len(i["sides"]) == 2)
    for a, b in pairs:
        add(
            "contact/" + a + "/" + b,
            chain=chain,
            fit=[fitted[a], fitted[b]],
            moving=[motion[a], motion[b]],
        )
    visual = add(
        "visual",
        kit=visible,
        identity=snapshot.get("identity"),
        body=body["file"] if body else None,
        motion=motion,
        chain=chain,
        fitted=fitted,
        views=snapshot["views"],
        states=snapshot["states"],
    )
    # The complete snapshot binds visibility assessments to versions, sampling and all layers.
    return {"checks": checks, "scope": digest(snapshot) if visual else None}


def recheck(before, after, evidence=None, catalog=None, base=None):
    """Only operator-attested passes bound to prior keys and proof bytes are reusable."""
    prior = build(before)["checks"]
    current = build(after)["checks"]
    if evidence is None:
        evidence = {}
    require(
        isinstance(evidence, dict) and evidence.keys() <= prior.keys(),
        "unknown evidence check",
    )
    for name, receipt in evidence.items():
        keys(receipt, ("key", "result", "proof", "sha256"))
        require(
            receipt["result"] in ("pass", "fail")
            and _sha(receipt["key"])
            and _sha(receipt["sha256"]),
            "invalid receipt",
        )
        require(
            receipt["key"] == prior[name]["key"],
            "receipt belongs to different inputs: " + name,
        )
        require(
            sha(asset(receipt["proof"], catalog, base)) == receipt["sha256"],
            "proof changed: " + name,
        )
    reuse, redo = [], {}
    for name, check in current.items():
        old = prior.get(name)
        if check["unknown"]:
            reason = {"unknown": check["unknown"]}
        elif old is None:
            reason = "new"
        elif old["key"] != check["key"]:
            reason = {
                "changed": [
                    k for k, v in check["inputs"].items() if old["inputs"].get(k) != v
                ]
            }
        elif name not in evidence:
            reason = "no proof"
        elif evidence[name]["result"] != "pass":
            reason = "previous failure"
        else:
            reuse.append(name)
            continue
        redo[name] = reason
    return {
        "reuse": reuse,
        "repeat": redo,
        "removed": sorted(prior.keys() - current.keys()),
        "scope": "Prior evidence only. No new collision test or approval.",
    }


def overlap(snapshot, hit, decision=None, catalog=None, base=None):
    """Review one stable hidden overlap. Keep the original measured count regardless."""
    keys(
        hit,
        (
            "pair",
            "parts",
            "side",
            "area",
            "clip",
            "frames",
            "mesh",
            "count",
            "metric",
            "recurs",
        ),
    )
    plan = build(snapshot)
    require(
        isinstance(hit["pair"], list)
        and len(hit["pair"]) == 2
        and all(_text(k) and "/" not in k for k in hit["pair"]),
        "expected pair",
    )
    check = "contact/" + "/".join(hit["pair"])
    require(check in plan["checks"], "unknown pair or wrong order")
    require(
        isinstance(hit["parts"], list)
        and len(hit["parts"]) == 2
        and all(_text(k) for k in hit["parts"])
        and _text(hit["area"])
        and hit["mesh"] in ("detail", "lod")
        and type(hit["recurs"]) is bool,
        "incomplete contact region",
    )
    require(
        isinstance(hit["side"], list) and len(hit["side"]) == 2,
        "need sides for both surfaces",
    )
    for name, side in zip(hit["pair"], hit["side"]):
        allowed = (
            (".L", ".R", "center")
            if name == "body"
            else snapshot["items"][name]["sides"]
        )
        require(side in allowed, "unavailable side")
    if hit["pair"][0] == hit["pair"][1]:
        require(hit["side"][0] != hit["side"][1], "pair requires opposite sides")
    sample = snapshot["sampling"]
    require(
        sample
        and (
            hit["clip"] in sample["clips"] or hit["clip"] == "Rest" and sample["rest"]
        ),
        "unexamined clip",
    )
    start, end = hit["frames"]
    numeric(start, "first frame", 0, 1e9)
    numeric(end, "last frame", start, 1e9)
    numeric(hit["count"], "contact count", 1, 1e9, integer=True)
    keys(hit["metric"], ("name", "value", "unit"))
    require(
        _text(hit["metric"]["name"]) and _text(hit["metric"]["unit"]),
        "missing measurement",
    )
    numeric(hit["metric"]["value"], "measurement", -1e9, 1e9)
    key = digest([plan["scope"], hit]) if plan["scope"] else None
    status = "review"
    if decision is not None:
        keys(
            decision,
            (
                "key",
                "accepted",
                "author",
                "reason",
                "evidence",
                "evidence_sha256",
                "checks",
            ),
        )
        required = (
            "stable",
            "hidden",
            "both_meshes",
            "all_views",
            "inventory",
            "layer_removed",
            "back",
            "transitions",
            "equip_and_remove",
            "silhouette",
            "shadow",
            "motion",
            "support",
        )
        keys(decision["checks"], required)
        require(
            _text(decision["author"])
            and _text(decision["reason"])
            and _text(decision["evidence"])
            and _sha(decision["evidence_sha256"]),
            "missing decision or evidence",
        )
        require(
            sha(asset(decision["evidence"], catalog, base))
            == decision["evidence_sha256"],
            "changed visibility evidence",
        )
        if (
            key
            and decision["key"] == key
            and decision["accepted"] is True
            and all(decision["checks"][k] is True for k in required)
        ):
            status = "accepted-hidden"
    return {"status": status, "key": key, "raw": hit}
