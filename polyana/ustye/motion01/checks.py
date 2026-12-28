"""Domain-specific evidence checks. No global pass mark for an asset."""

import csv
from itertools import combinations
from math import dist, isfinite

from stage import digest, js, require

BODIES = {
    "human_m": "Человек",
    "human_f": "Человек",
    "orc_m": "Орк",
    "orc_f": "Орк",
    "saive_m": "Сайвэ",
    "saive_f": "Сайвэ",
    "issar_m": "Иссар",
    "issar_f": "Иссар",
}
CLIPS = ("Climb", "ClimbGear")
LEGS = ("FL", "FR", "HL", "HR")


def number(x):
    require(type(x) in (float, int) and isfinite(x), "Нет конечного числа")
    return x


def body_id(fit, book):
    key = fit["key"]
    require(key in BODIES and key in book["rig01"], "Нет стандартного профиля тела")
    ref = book["rig01"][key]
    require(fit["body"] == ref, "Чужой риг")
    for slot in ("glb", "bind"):
        require(
            fit["sources"][ref + "/" + slot] == book["sources"][ref][slot],
            "Изменилась форма или привязка",
        )
    return ref


def contacts(raw, nodes):
    pairs = raw["pairs"]
    require(len(nodes) == 27 and len(set(nodes)) == 27, "Неполный комплект")
    require(
        len(pairs) == 351
        and {tuple(sorted(p)) for p in pairs} == set(combinations(sorted(nodes), 2)),
        "Не все пары",
    )
    out = {}
    for pair in pairs:
        key = "/".join(pair)
        cases = raw["overlap"].get(key, {})
        require(set(cases) <= set(raw["coverage"]), "Неизвестный клип")
        out[key] = {}
        for clip in CLIPS:
            require(raw["coverage"][clip] == 77, "Нет 77 отсчётов")
            trace = [0] * 77
            for t, n in cases.get(clip, []):
                require(
                    number(t) * 2 in range(77) and type(n) is int and n > 0,
                    "Неверный контакт",
                )
                i = int(t * 2)
                require(not trace[i], "Повтор времени")
                trace[i] = n
            out[key][clip] = trace
    require(set(raw["overlap"]) <= set(out), "Посторонняя пара")
    return out


def compare(series):
    rows = []
    for pair, clips in series.items():
        a, b = [clips[k] for k in CLIPS]
        if not any(a + b):
            continue
        n, m = [sum(x > 0 for x in v) for v in (a, b)]
        status = (
            "new"
            if not n
            else "removed"
            if not m
            else "more"
            if m > n
            else "less"
            if m < n
            else "same"
        )
        rows.append(
            {
                "pair": pair,
                "before": n,
                "after": m,
                "peak_a": max(a),
                "peak_b": max(b),
                "status": status,
                "first": next(
                    (i / 2 for i, (l, r) in enumerate(zip(a, b)) if r and not l), None
                ),
                "frame": b.index(max(b)) / 2 if m else None,
                "values": [a, b],
            }
        )
    return rows


def orc(folder, mode):
    root = folder / "orc"
    fit = js(root / "room/orc_m/fit.json")
    book = js(folder / "rigs.json")
    ref = body_id(fit, book)
    require(fit["key"] == "orc_m", "Требуется исходная примерка орка")
    data = js(root / "checks/contacts.json")
    series = {}
    result = {
        "body": ref,
        "rows": {},
        "profiles": [[BODIES[k], k[-1], book["rig01"].get(k)] for k in BODIES],
    }
    for mesh in ("detail", "lod"):
        spec = fit["meshes"][mesh]
        require(
            spec["sha256"]
            == data[mesh]["sha256"]
            == digest(root / f"room/orc_m/{mesh}.glb"),
            "GLB не соответствует протоколу",
        )
        series[mesh] = contacts(data[mesh], spec["nodes"])
        rows = compare(series[mesh])
        result["rows"][mesh] = [
            r for r in rows if mode != "quick" or r["pair"] == "E37.L/EQ17"
        ]
    if mode != "quick":
        from surfaces import inspect

        result["sections"] = inspect(root, series)
        result["disagreements"] = sum(
            t["strict"] != t["bvh"] for t in result["sections"]
        )
    return result


def spring(m, stats, limits, engine, blender):
    require(
        m["fps"] == 60 and stats["form"] == "Hound" and stats["samples"] == 269,
        "Другая проба",
    )
    c = m["clips"]["spring"]
    require(
        set(c["contacts"]) == set(stats["windows"]) == set(LEGS),
        "Неполная разметка опор",
    )
    out = {"legs": [], "alerts": []}

    def check(ok, msg):
        if not ok:
            out["alerts"].append(msg)

    for leg in LEGS:
        track = c["paws"][leg]
        require(
            len(track) == 68
            and all(
                len(r) == 4 and abs(number(r[0]) - i / 60) < 1e-6
                for i, r in enumerate(track)
            ),
            "Время лапы",
        )
        require(
            len(c["contacts"][leg]) == len(stats["windows"][leg]) == 1,
            "Нужно одно окно на лапу",
        )
        start, end = c["contacts"][leg][0]
        lo, hi = round(number(start) * 60), round(number(end) * 60)
        require(
            0 <= lo < hi < len(track)
            and abs(start - lo / 60) < 1e-6
            and abs(end - hi / 60) < 1e-6,
            "Границы опоры",
        )
        pose = [[number(x) for x in v[1:]] for v in track]
        slip = [1000 * dist(pose[lo], pose[i]) for i in range(lo, hi + 1)]
        win = stats["windows"][leg][0]
        require(
            [win["first"], win["last"]] == [lo * 4, hi * 4]
            and lo * 4 <= win["tick"] <= hi * 4,
            "Окна не совпадают",
        )
        peak = number(win["peak"])
        require(peak >= 0, "Отрицательный уход")
        check(max(slip) < 5 and peak < 5, leg + " · уход опоры")
        angles = stats["max_bends"][leg]
        for a, k in zip(angles, ["bend_limits", "heel_limits"], strict=True):
            mn, mx = limits["chains"][leg[0]][k]
            check(mn <= number(a) <= mx, leg + " · пик угла " + k)
        out["legs"].append(
            {
                "leg": leg,
                "start": lo,
                "end": hi,
                "peak": peak,
                "tick": win["tick"],
                "keys": max(slip),
                "angles": angles,
            }
        )
    check(
        max(map(abs, map(number, stats["entry_exit"]))) < 1e-5
        and len(stats["entry_exit"]) == 4,
        "Стык движения",
    )
    check(abs(number(stats["velocity_join"])) < 1e-5, "Непрерывность при переходе")
    gd = engine["proof"]["spring"]
    bl = blender["clips"]["spring"]
    require(gd["samples"] == bl["ticks"] == 269, "Серия неполна")
    out["floor"] = []
    for label, lo, hi in [
        ("Roll01", stats["ground_min_mm"], stats["ground_max_mm"]),
        ("Blender", bl["minimum"], bl["maximum"]),
        ("Godot", gd["ground_min_mm"], gd["ground_max_mm"]),
    ]:
        require(number(lo) <= number(hi), "Обратный диапазон")
        check(-5 < lo <= hi < 5, label + " · высота")
        out["floor"].append([label, lo, hi])
    return out


def dog(folder):
    root = folder / "dog"
    export = js(root / "export.json")
    for f in ("Hound.glb", "motion.json"):
        require(digest(root / f) == export["sha256"][f], "Изменён вход Roll01")
    body = js(root / "body.json")
    limits = js(folder / "limits.json")
    require(body["id"] == limits["forms"]["Hound"]["id"], "Чужая Гончая")
    result = spring(
        js(root / "motion.json"),
        js(root / "spring.json"),
        limits,
        js(root / "godot.json"),
        js(root / "blender.json"),
    )
    result["body"] = body["id"]
    return result


def grab(rows, grip):
    import numpy as np

    out = []
    base = rows["original"]["P"]
    require(base.shape == (193, 34, 3), "База F03")
    for key in ["shape", "capture"]:
        r = rows[key]
        require(
            r["P"].shape == base.shape
            and r["peak"].shape == (193,)
            and r["xyz"].shape == (193, 55, 3),
            "Неверные размерности",
        )
        c = np.linalg.norm(r["P"][:, 1:] - base[:, 1:], axis=-1) * 1000
        require(
            np.isfinite(c).all()
            and np.isfinite(r["peak"]).all()
            and (r["peak"] >= 0).all(),
            "Ошибка траектории",
        )
        centre = float(np.percentile(c, 95))
        require(np.allclose(c, r["centres"], atol=1e-5), "Не совпала сверка центров")
        tip = (
            np.linalg.norm(r["xyz"][:, 42] - rows["original"]["xyz"][:, 42], axis=1)
            * 1000
        )
        require(np.isfinite(tip).all(), "Нет координат конца")
        g = grip[key]
        require(g["n"] == 57 and len(g["holding_mm"]) == 3, "Фаза захвата")
        quant = list(map(number, g["holding_mm"]))
        require(0 <= quant[0] <= quant[1] <= quant[2], "Нарушен порядок измерений")
        out.append(
            {
                "method": key,
                "centres": centre,
                "hold": quant[1],
                "tip": float(np.percentile(tip, 95)),
                "peak": float(r["peak"].max() * 1000),
                "frame": int(r["peak"].argmax()) / 4,
                "trace": (r["peak"] * 1000).round(5).tolist(),
            }
        )
    return out


def crab(folder):
    import numpy as np

    root = folder / "crab/metrics"
    raw = {}
    for k in ["original", "shape", "capture"]:
        with np.load(root / f"traces/{k}_F03_F03_Snatch.npz", allow_pickle=False) as z:
            raw[k] = {name: z[name] for name in ["P", "peak", "xyz", "centres"]}
    measurements = grab(raw, js(root / "grip.json"))
    with (root / "RESULTS.csv").open(encoding="utf-8-sig", newline="") as f:
        scores = [
            r
            for r in csv.DictReader(f)
            if r["clip"] == "F03_Snatch" and r["key"] == "F03"
        ]
    for row in measurements:
        (ref,) = [r for r in scores if r["method"] == row["method"]]
        for name, field in [
            ("peak", "mesh_max"),
            ("frame", "mesh_at"),
            ("centres", "p95"),
            ("tip", "fingerR"),
        ]:
            require(abs(row[name] - float(ref[field])) < 0.001, "Метрика F03 " + field)
        row["slip"] = number(float(ref["slip_world"]))
        row["contact"] = int(ref["contact_ok"])
        row["alerts"] = []
        if row["centres"] > 50 or row["tip"] > 30:
            row["alerts"].append("Метки вне порога")
        if row["contact"] != 1 or row["slip"] > 4:
            row["alerts"].append("Опора")
        if row["hold"] > 30:
            row["alerts"].append("Проверить захват")
    return measurements
