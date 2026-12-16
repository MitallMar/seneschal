from pathlib import Path
import numpy as np, json
from scipy.spatial import cKDTree

w = Path(__file__).parent
a, e, s = [np.load(w / n) for n in ("neutral.npz", "t8/E.npz", "t8/S.npz")]
print("face", np.max(abs(s["Face"] - e["Face"])))
assert np.array_equal(e["Face"], s["Face"])
for part in ["Body", "Coat"]:
    keys = (
        ["Body"]
        if part == "Body"
        else [n for n in a.files if not n.endswith("_t") and n not in ["Face", "Body"]]
    )

    def read(d):
        return np.vstack([d[k] for k in keys]) * [1, -1, 1]

    incoming = json.loads((w / (part + ".json")).read_text())
    p = read(a)
    delta = read(s) - read(e)
    r = np.array(list(incoming.values()))
    tree = cKDTree(p)
    dist, i = tree.query(r)
    print(
        part,
        len(p),
        len(r),
        np.percentile(dist, [0, 50, 95, 100]),
        len(np.unique(i)),
        p[i[dist.argmax()]],
        r[dist.argmax()],
    )
    pairs = tree.query_pairs(0.0001, output_type="ndarray")
    diff = np.linalg.norm(delta[pairs[:, 0]] - delta[pairs[:, 1]], axis=1).max(
        initial=0
    )
    print("diff", diff)
    assert diff < 0.001 and dist.max() < 0.001
    (w / (part + "_t8.json")).write_text(
        json.dumps({k: [incoming[k], delta[j].tolist()] for k, j in zip(incoming, i)})
    )
