"""Build a portable local motion atlas. No third-party JS, URLs or off-disk requests."""

import base64
import json

from reach import leg_lengths
from tracks import GAITS, HERE, KEYS, LEGS, Rotation, np, require
from transfer import annotate, generate, input_only

TITLE = {"Hound": "Гончая", "Matron": "Матёрая", "Flanker": "Обходчица"}
CLIP = {
    "run": "Бег",
    "walk": "Шаг",
    "trot": "Рысь",
    "stop": "Торможение",
    "start": "Разгон",
    "alert": "Настороженность",
    "bite": "Укус",
    "prepare": "Подготовка",
    "strike": "Выпад",
    "miss": "Промах",
    "fall": "Падение",
    "hit": "Попадание",
    "interrupt": "Прерывание",
    "trotIn": "Выход на рысь",
    "trotOut": "Остановка с рыси",
    "walkIn": "Начало шага",
    "walkOut": "Остановка с шага",
    "walkTrot": "Шаг → рысь",
    "trotWalk": "Рысь → шаг",
    "trotRun": "Рысь → бег",
    "runTrot": "Бег → рысь",
}
for side, s in (("Left", "влево"), ("Right", "вправо")):
    for name, value in (
        ("flank", "Обход"),
        ("block", "Заслон"),
        ("watch", "Дозор"),
        ("pin", "Прижим"),
        ("release", "Отпускание"),
    ):
        CLIP[name + side] = value + " " + s
    CLIP["step" + side + "45"] = "Доворот " + s + " 45°"
    for a in ("90", "180", "360"):
        CLIP["leap" + side + a] = "Прыжок " + s + " " + a + "°"
        if a != "360":
            CLIP[side.lower() + a] = "Поворот " + s + " " + a + "°"


def pack(a, dtype="<f4"):
    if dtype in ("<i2", "<u2", "u1"):
        bounds = np.iinfo(dtype)
        require(a.min() >= bounds.min and a.max() <= bounds.max, "quantization")
    return base64.b64encode(np.ascontiguousarray(a, dtype=dtype).tobytes()).decode("ascii")


def scene(p):
    q = Rotation.from_matrix(p.rot.reshape(-1, 3, 3)).as_quat()
    holds = p.hold.astype(int) @ (1 << np.arange(4))
    return {
        "pos": pack(p.pos * 1000),
        "rot": pack(np.rint(q * 32767), "<i2"),
        "holds": pack(holds, "u1"),
        "n": len(p.time),
        "id": p.clip,
        "title": CLIP[p.clip],
    }


def model(r, rigs, study, labels, before):
    kind = r.kind
    g = r.g
    v, j, w, f = g.geometry()
    require(len(v) < 65536, "index overflow")
    require(
        g.names == rigs["Hound"].names and np.array_equal(r.parents, rigs["Hound"].parents),
        "different orders",
    )
    geom = {
        "v": pack(v * 1000),
        "i": pack(j, "u1"),
        "w": pack(np.rint(w * 65535), "<u2"),
        "f": pack(f, "<u2"),
    }
    model = {
        "name": TITLE[kind],
        "version": KEYS[kind],
        "mesh": geom,
        "rest": (r.rest * 1000).tolist(),
        "vectors": (r.vector * 1000).tolist(),
        "lengths": [(leg_lengths(r, leg) * 1000).tolist() for leg in LEGS],
        "pad": [(np.array(r.book["paw_rest"][leg]) * 1000).tolist() for leg in LEGS],
    }
    clips = {}
    for c, p in r.clips.items():
        data = scene(p)
        crowd = labels[KEYS[kind]]["hits"][c]
        data["hit"] = [[i for i, n in crowd[s]] for s in "LR"]
        data["span"] = study["motion"][kind]["clips"][c]["span_deg"]
        if c in GAITS:
            rest, s = input_only(r, c)
            others = [d for k, d in rigs.items() if k != kind]
            data["pred"] = []
            for ji, leg in enumerate(LEGS):
                row = next(
                    x
                    for x in study["transfer"]["data"]
                    if (x["kind"], x["gait"], x["leg"]) == (kind, c, leg)
                )
                pred = {}
                for key, count in (("plain", 0), ("held", 0), ("one", 1), ("four", 4), ("six", 6)):
                    marks = annotate(p, ji, count) if count else None
                    chain, _ = generate(rest, s, others, c, ji, correct=(key != "plain"), hints=marks)
                    pred[key] = {"points": pack(chain * 1000), "metrics": row[key]}
                data["pred"].append(pred)
        if c == "run" and kind == "Hound":
            data["old"] = scene(before.clips[c])
            data["old"]["hit"] = [[i for i, n in labels["DI-0001@v10"]["hits"][c][s]] for s in "LR"]
        clips[c] = data
    model["clips"] = clips
    model["joints"] = study["motion"][kind]["joints"]
    return model


def build(rigs, before, study, labels, out):
    content = {
        "bodies": {k: model(r, rigs, study, labels, before) for k, r in rigs.items()},
        "bones": rigs["Hound"].names,
        "parents": rigs["Hound"].parents.tolist(),
        "links": [item for item in study["ranks"]["results"] if item["step"] == 0.001],
        "drivers": study["ranks"]["groups"],
    }
    html = (HERE / "viewer.html").read_text("utf8")
    require(html.count("/*DATA*/") == 1, "data placeholder")
    raw = json.dumps(content, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    require("</" not in raw, "unsafe inline data")
    target = out / "index.html"
    target.write_text(html.replace("/*DATA*/", raw), encoding="utf-8", newline="\n")
    print("ATLAS", target.stat().st_size, "bytes")
