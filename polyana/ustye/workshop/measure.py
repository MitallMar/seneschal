"""Small independent measurements on exported channels and imported poses."""
import hashlib
import json
import math
import struct


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def file_hash(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def channels(data):
    n = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20+n])
    base = 28 + n

    def block(i):
        a = doc["accessors"][i]
        view = doc["bufferViews"][a["bufferView"]]
        require(a["componentType"] == 5126 and "byteStride" not in view,
                "Для анимаций требуются непрерывные массивы float32")
        size = 4 * a["count"] * {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
        start = base + view.get("byteOffset", 0) + a.get("byteOffset", 0)
        return memoryview(data)[start:start+size]

    for clip in doc.get("animations", []):
        for ch in clip["channels"]:
            target = ch["target"]
            bone = doc["nodes"][target["node"]]["name"]
            s = clip["samplers"][ch["sampler"]]
            yield (clip["name"], bone, target["path"], block(s["input"]),
                   block(s["output"]), s.get("interpolation", "LINEAR"))


def read_tracks(p):
    result = {}
    for clip, bone, kind, t, data, interp in channels(p.read_bytes()):
        key = (clip, bone, kind)
        require(key not in result, f"Две дорожки {key}")
        result[key] = (tuple(x[0] for x in struct.iter_unpack("<f", t)),
                       hashlib.sha256(data).hexdigest(), interp)
    return result


def shift_paw(p, target):
    """Fault injection in a derived GLB. Refuse shared accessors."""
    b = bytearray(p.read_bytes())
    original = read_tracks(p)
    key = ("F02_Run", "paw.R1", "translation")
    for clip, bone, kind, _, values, _ in channels(b):
        if (clip, bone, kind) == key:
            for j in range(4, len(values), 12):
                struct.pack_into("<f", values, j, struct.unpack_from("<f", values, j)[0] + .02)
    with target.open("xb") as f:
        f.write(b)
    now = read_tracks(target)
    require([k for k in original if original[k] != now[k]] == [key], "Подмена затронула чужой канал")


def grounded(a, s, u):
    if "stance" in s:
        return (u + a["phase_offset"] + 1e-6) % 1 <= s["stance"] + 2e-6
    if "ground" in s:
        start, end = a[s["ground"]]
        return start - 1e-6 <= u <= end + 1e-6
    if "air" in s:
        spans = a[s["air"]]
        if spans and not isinstance(spans[0], list):
            spans = [spans]
        return not any(x + 1e-5 < u < y - 1e-5 for x, y in spans)
    return True


def distance(curve, u):
    v = min(1., max(0., (u - .25) * 2))
    return {"linear": u, "cubic": 1.5*u - .5*u**3, "quadratic": 2*u - u*u,
            "smooth": v*v*(3 - 2*v), "ease": u*u*(3 - 2*u)}[curve]


def segment(spec, label, rows, duration, observed, source):
    s = spec["segments"][label]
    n = math.floor(duration * 60 + .5)
    require(n > 0 and len(rows) == n + 1, f"{label} · неполная серия")
    cycles = s.get("cycles", 1)
    require(type(cycles) is int and 1 <= cycles <= 20, "cycles")
    result = {"clip": s["clip"], "duration": duration, "samples": n * cycles + 1,
              "tracks": {}, "issues": [], "min_feet": len(spec["points"]), "peaks": {}}
    for bone in s.get("watch", []):
        t = source[s["clip"], bone, "rotation"][0]
        actual = observed.get(bone, [])
        missing = [k for k in t if not any(abs(v-k) < 1e-5 for v in actual)]
        result["tracks"][bone] = dict(source=len(t), imported=len(actual), missing=missing)
        if not actual or (spec.get("keep_keys") and (missing or len(actual) != len(t))):
            result["issues"].append("keys:" + bone)
    points, last, positions = spec["points"], {}, {}
    dx, dz = s.get("delta", [0., 0.])
    for j in range(n * cycles + 1):
        turn = min(cycles - 1, j // n)
        k = j - turn*n
        row = rows[k]
        u = k / n
        factor = turn + distance(s.get("curve", "linear"), u)

        def peak(name, metres, bone):
            value = max(0., metres * 1000)
            if value > result["peaks"].get(name, {}).get("mm", -1):
                result["peaks"][name] = dict(mm=value, bone=bone, frame=j, phase=u,
                                              time_s=(turn + u)*duration)
        peak("skin", -row["bottom"], "mesh")
        require(set(row["feet"]) == set(points), "Пропуск опоры")
        for bone, a in points.items():
            x, y, z = row["feet"][bone]
            xyz = (x + dx*factor, y, z + dz*factor)
            positions[j, bone] = xyz
            peak("sink", -y, bone)
            if grounded(a, s, u):
                base = last.setdefault(bone, xyz)
                peak("drift", math.dist(xyz[::2], base[::2]), bone)
                peak("contact", abs(y), bone)
            else:
                last.pop(bone, None)
        result["min_feet"] = min(result["min_feet"], len(last))
    if result["min_feet"] < s["min_feet"]:
        result["issues"].append("support")
    if points and "contact" not in result["peaks"]:
        result["issues"].append("no_contact")
    result["issues"].extend(k for k, v in result["peaks"].items() if v["mm"] > spec["limit_mm"])
    return result, positions


def assess(spec, raw, geo, source):
    issues = []
    if raw["triangles"] != geo["triangles"]:
        issues.append("import_triangles")
    if raw["bones"] != spec.get("bones", 0):
        issues.append("bones")
    if "size_m" in spec and (math.dist(raw["size_m"], spec["size_m"]) > .0001 or abs(raw["floor"]) > .0001):
        issues.append("scale")
    if "front_z" in spec and (raw["front_z"] is None or abs(raw["front_z"] - spec["front_z"]) > .0001):
        issues.append("orientation")
    for name, (_, _, end) in geo["clips"].items():
        if abs(raw["durations"].get(name, -1) - end) > 1e-4:
            issues.append("clip:" + name)
    measured, positions = {}, {}
    for label, s in spec.get("segments", {}).items():
        r, pos = segment(spec, label, raw["samples"][label], raw["durations"][s["clip"]],
                         raw["tracks"][label], source)
        measured[label], positions[label] = r, pos
        issues.extend(f"{label}:{i}" for i in r["issues"])
    if geo["zero_area"]:
        issues.append("degenerate_triangles")
    return dict(id=spec["id"], name=spec["name"], sha256=geo["sha256"],
                rig=spec.get("rig"), tex=spec.get("tex"), file=spec["file"],
                limit_mm=spec.get("limit_mm"), triangles=raw["triangles"], bones=raw["bones"],
                materials=geo["materials"], zero_area=geo["zero_area"], size_m=raw["size_m"],
                clips=geo["clips"], segments=measured, issues=issues,
                skipped=[c for c in geo["clips"] if not any(s["clip"] == c for s in measured.values())],
                motion="measured" if measured else "not_applicable"), positions


def transfer(rule, models, tracks, positions):
    pair = [rule["from"], rule["to"]]
    result = {"from": pair[0], "to": pair[1], "channels": {}, "samples": 0, "max_mm": 0., "issues": []}
    for label in rule["segments"]:
        def subset(key):
            name = models[key]["segments"][label]["clip"]
            return {(bone, kind): data for (clip, bone, kind), data in tracks[key].items() if clip == name}
        a, b = map(subset, pair)
        require(a and a.keys() == b.keys(), label + " · различается состав каналов")
        changed = sorted(k for k in a if a[k] != b[k])
        if any(bone not in rule["allow"] for bone, _ in changed):
            result["issues"].append("channels:" + label)
        result["channels"][label] = dict(total=len(a), same=len(a)-len(changed), changed=changed)
        x, y = [positions[c][label] for c in pair]
        require(x and x.keys() == y.keys(), label + " · разные отсчёты")
        result["samples"] += len(x)
        delta, frame, bone = max((math.dist(x[k], y[k])*1000, *k) for k in x)
        if delta > result["max_mm"]:
            result.update(max_mm=delta, peak=dict(label=label, frame=frame, bone=bone))
    if result["max_mm"] > rule["tolerance_mm"]:
        result["issues"].append("position")
    return result
