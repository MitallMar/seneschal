"""Direct 240 Hz playback cache from the delivered GLB and the single parent route."""

import shutil
import sys
from pathlib import Path

from audit import trace
from morph import GLB, HERE, LEGS, PROFILE, Body, np, read
from screen import data, model, script


def combined(b, folder, order):
    book = read(folder / "motion.json")
    g = GLB(folder / (b.kind + ".glb"))
    clips = []
    regions = []
    phases = []
    first = 0
    base = np.eye(4)
    for name in order:
        clip = book["clips"][name]
        d = trace(b, g, book, name)
        n = len(d["sk"])
        d["sk"] = base @ d["sk"]
        for i, row in enumerate(d["contact"]):
            for point in row:
                point[1:4] = (base @ np.r_[point[1:4], 1])[:3].round(5).tolist()
        base = d["sk"][-1, 0] @ np.linalg.inv(b.rest[0])
        events = clip["events"]
        if name == "fall":
            events = [{"t": 0, "name": "Падение"}, {"t": 28 / 60, "name": "Правый бок"}]
        elif name in ("start", "launch"):
            events = [{"t": 0, "name": "Разгон"}]
        elif name == "run":
            events = [{"t": 0, "name": "Бег"}]
        for event in events:
            phases.append([first + round(event["t"] * 240), event["name"]])
        support = []
        for i in range(n):
            held = [
                k
                for k, spans in d["windows"].items()
                if any(r["first"] <= i <= r["last"] for r in spans)
            ]
            support.append(held)
        d["held"] = support
        del d["v"]
        clips.append(d)
        regions.append({"name": name, "start": first, "last": first + n - 1})
        first += n - 1

    def merge(k):
        return np.concatenate([d[k][:-1] for d in clips] + [clips[-1][k][-1:]])

    def listing(k):
        return [r for d in clips for r in d[k][:-1]] + [clips[-1][k][-1]]

    sk = merge("sk")
    bank = np.concatenate(
        [np.unwrap(merge("bank")[:, j, None], period=360, axis=0) for j in [0, 1]], axis=1
    )
    angles = {
        leg: np.concatenate([d["angles"][leg][:-1] for d in clips] + [clips[-1]["angles"][leg][-1:]])
        .round(2)
        .tolist()
        for leg in LEGS
    }
    audit = read(folder / ("spring.json" if "spring" in order else "audit.json"))
    edges = {
        name: {k: b.v[x["vertex"]].tolist() for k, x in book["clips"][name].get("edges", {}).items()}
        for name in order
    }
    return dict(
        **data(b, sk),
        edges=edges,
        frames=len(sk),
        height=b.height,
        hz=240,
        events=phases,
        regions=regions,
        support=listing("held"),
        contact=listing("contact"),
        bank=bank.round(2).tolist(),
        ground=merge("floor").round(3).tolist(),
        angles=angles,
        chain=PROFILE["chains"],
        audit=audit,
        form=b.kind,
    )


def publish_data(folder, dest, b, order=("fall", "recover"), name="keys"):
    dest.mkdir(exist_ok=True, parents=True)
    pack = combined(b, folder, order)
    script(dest / (name + ".js"), "take", pack)
    model(b, dest / "model.js")
    shutil.copyfile(HERE / "render.js", dest / "render.js")
    (dest / "studio.html").write_text(
        """<!doctype html><meta charset="utf-8">
<style>*{margin:0}canvas{display:block}</style><canvas id="view"></canvas>
<script src="model.js"></script><script src="keys.js"></script><script src="render.js"></script>
<script>scene=new Theatre(view);ready=scene.load(modelData,take)</script>""",
        encoding="utf-8",
    )
    print(b.kind, pack["frames"], "ticks", pack["regions"])


if __name__ == "__main__":
    publish_data(
        Path(sys.argv[1]), Path(sys.argv[2]), Body(sys.argv[3] if len(sys.argv) > 3 else "Hound")
    )
