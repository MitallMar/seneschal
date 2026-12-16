from pathlib import Path
import cv2 as cv, numpy as np, sys, concurrent.futures as cf

w = Path(__file__).parent
cv.setNumThreads(1)
tags = sys.argv[1:]


def inspect(i):
    imgs = [
        cv.imdecode(
            np.frombuffer(
                (w / t / "film" / f"Flight.{i:04d}.png").read_bytes(), np.uint8
            ),
            cv.IMREAD_COLOR,
        )
        for t in tags
    ]
    assert all(x is not None and x.shape == (540, 960, 3) for x in imgs), i
    row = []
    for j in range(len(imgs)):
        for k in range(j):
            a, b = imgs[j], imgs[k]
            row.extend(
                [
                    float(cv.absdiff(a, b).mean()),
                    float(
                        (
                            cv.absdiff(
                                cv.resize(a, (120, 68), interpolation=cv.INTER_AREA),
                                cv.resize(b, (120, 68), interpolation=cv.INTER_AREA),
                            )
                            > 32
                        ).mean()
                    ),
                ]
            )
    return row + [float(x.max()) for x in imgs]


with cf.ThreadPoolExecutor(4) as pool:
    m = np.array(list(pool.map(inspect, range(1364))))
np.savetxt(w / ("".join(tags) + ".csv"), m, delimiter=",")
print(tags, np.round(np.percentile(m, [50, 95, 100], axis=0), 5), np.argmax(m, axis=0))
for t, v in zip(tags, m[:, -len(tags) :].T):
    print(t, "black", np.where(v == 0)[0])
assert np.all((m[:, -len(tags) :] == 0) == (m[:, [-1]] == 0))
