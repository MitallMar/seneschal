"""Paired, order-balanced checks on two 2046x1280 runs."""

from read import root, read, series
import cv2, json, numpy as np
from collections import defaultdict


def samples(tag):
    d = root / tag
    s = read(d / "setup.json")
    assert s["counts"]["G"] == [500, 31783] and s["frames"] == 96
    assert s["status"]["cv"] == [0, -1, 1]
    result = []
    for i, m, v, size, vals, ids, gpu, cam in series(tag):
        assert size == (2046, 1280)
        rows = read(d / f"{i:02}.json")
        t = np.array([r[4] for r in rows])
        assert np.max(abs(np.diff(t) - 1 / 30)) < 0.0001, (tag, i)
        assert all(r[3] == [2046, 1280] for r in rows[60:])
        if i == 8:
            continue  # shot commands distort GPU timings
        assert np.isfinite(vals).all() and vals[0] > 5
        assert ids == {str(s["pid"])}, (tag, i, ids)
        imgs = [p.relative_to(root).as_posix() for p in sorted(d.glob(f"{i:02}_*.png"))]
        assert len(imgs) == 2
        result.append((m, v, vals, cam, t, imgs))
    return result


def summarize():
    pairs = []
    times = defaultdict(list)
    one, two = samples("First"), samples("Second")
    assert len(one) == len(two) == 8
    for i, (a, b) in enumerate(zip(one, two)):
        if a[0] != "A":
            a, b = b, a
        assert a[0] == "A" and b[0] == "FGTU15" and a[1] == b[1] == i % 4
        assert np.allclose(a[3], b[3], rtol=0, atol=0.0001)
        assert np.allclose(a[4], b[4], rtol=0, atol=0.0001)
        delta = []
        for old, new in zip(a[-1], b[-1]):
            x, y = [cv2.imread(str(root / p), cv2.IMREAD_GRAYSCALE) for p in (old, new)]
            assert x.shape == y.shape == (1280, 2046) and min(x.std(), y.std()) > 10
            diff = cv2.absdiff(x, y)
            delta.append([round(diff.mean(), 2), round((diff > 15).mean() * 100, 2)])
        print(
            i,
            "GPU, shadow, frame, p95",
            *[v[2][[0, 1, 7, 8]].round(2) for v in (a, b)],
            "delta",
            delta,
        )
        times[i % 4].append([a[2], b[2]])
        pairs.append(dict(a=a[-1], b=b[-1], diff=delta))
    results = []
    for i in range(4):
        t = np.mean(times[i], axis=0)[:, [0, 1, 7, 8]].round(2)
        print(i, t.tolist())
        results.append(t.tolist())
    (root / "data.js").write_text(
        "const report=" + json.dumps(dict(cases=pairs, summary=results)) + ";\n"
    )


if __name__ == "__main__":
    summarize()
