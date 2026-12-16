from prepare import *
import base64

read = lambda n: json.loads((root / n).read_text())
s = read("scene.json")
s["proposal"] = read("approach.json")
s["hits"] = read("walk.json")
s["changed"] = read("reroute.json")
s["stats"] = read("result.json")
a = np.linspace(-40, 40, 501)
xx, yy = np.meshgrid(a[::-1], a, indexing="ij")
h = height(np.stack([xx, yy], -1))
s["z"] = base64.b64encode(
    np.clip((h + 2) * 80, 0, 255).astype("uint8").tobytes()
).decode()
s["edge"] = [[x, float(p.shore_y(x))] for x in a]


def rounded(o):
    if isinstance(o, list):
        return [rounded(x) for x in o]
    if isinstance(o, dict):
        return {k: rounded(x) for k, x in o.items()}
    return round(o, 4) if type(o) == float else o


html = (
    (root / "map.tpl")
    .read_text(encoding="utf-8-sig")
    .replace("/*DATA*/", json.dumps(rounded(s), separators=(",", ":")))
)
(root / "grove.html").write_text(html, encoding="utf-8")
