"""Видимая доля травы по режиму ShadingModel. Убираем чёрные поля."""

import json
import cv2
import numpy as np
from prepare import work


def grass(mode, i):
    d = work / ("mask2" + mode)
    row = json.loads((d / "frames.json").read_text())[i]
    assert abs(row[1] - (i + 3) / 30) < 1e-4 and row[-2:] == [1355, 742]
    im = cv2.imread(str(d / ("%03d.png" % i)))[:, 18:-18, :].astype(np.float32)

    # Покадровая оценка по ближайшей из трёх меток BGR с учётом сглаживания краёв.
    def dist(bgr):
        return np.sum((im - np.array(bgr, dtype=np.float32)) ** 2, axis=2)

    return dist([230, 123, 123]) < np.minimum(dist([89, 255, 89]), dist([123, 89, 89]))


for mode in ("Base", "Nano", "Area"):
    for i in (90, 210):
        a = np.array([grass(mode, j) for j in range(i, i + 60, 15)])
        print(
            mode,
            i,
            "cover %",
            np.round(100 * a.mean(axis=(1, 2)), 2),
            "mean",
            round(100 * a.mean(), 2),
            "change pp / 0.5s",
            round(100 * np.mean(a[1:] != a[:-1]), 2),
        )
        if i == 210:
            print(
                "bands %",
                [
                    round(100 * a[:, s:t].mean(), 2)
                    for s, t in [(140, 235), (235, 430), (430, 742)]
                ],
            )
