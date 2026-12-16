from report import *
from pathlib import Path
import json


def add(rows, key, title, series, base):
    entries = []
    for i, (m, v, t, pose, p) in enumerate(series[:3]):
        assert v == i
        indices = [j for j, x in enumerate(series) if x[0] == m and x[1] == v]
        med = np.mean([series[j][2] for j in indices], axis=0)
        dif = same(base[i], series[i])
        entries.append(
            dict(
                img=p.as_posix(),
                gpu=round(med[0], 2),
                shadow=round(med[1], 2),
                frame=round(med[4], 2),
                diff=np.round(dif, 3).tolist(),
            )
        )
    rows[key] = dict(title=title, views=entries)
    print(
        key,
        "gpu",
        *[e["gpu"] for e in entries],
        "shadow",
        *[e["shadow"] for e in entries],
        "MAE",
        *[e["diff"][1] for e in entries],
        "%15",
        *[e["diff"][3] for e in entries],
    )


def build():
    rows = {}
    ctrl = read("c500")[:3]
    add(rows, "full", "Все тени", ctrl, ctrl)
    for r in [100, 150, 200, 250, 500]:
        add(rows, "r" + str(r), str(r) + " м", read("r" + str(r)), ctrl)
    print("Контроль после переключения")
    for r in [100, 150, 200, 250, 500]:
        print(r, *[round(a[2][0], 2) for a in read("r" + str(r))[3:6]])
    if Path("l500T/frames.json").exists():
        ref = read("l500T")[:6]
        for m, r in zip("QRST", [50, 100, 150, 200]):
            tag = "l500" + m
            if not Path(tag + "/frames.json").exists():
                continue
            ser = read(tag)[:6]
            add(rows, tag, str(r) + " м", ser, ref)
            print(
                "  GPU повторы",
                *[round(x[2][0], 2) for x in ser[:6]],
                "повтор MAE",
                *[round(same(ref[i], ser[i])[1], 2) for i in range(3, 6)],
            )
    Path("data.js").write_text(
        "const data=" + json.dumps(rows, ensure_ascii=False, indent=1) + ";\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    build()
