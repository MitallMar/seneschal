"""Проверка окон CSV, камеры, снимков, VSM и закрытой трассы."""

import csv, json, re, statistics as st, sys, shutil
import numpy as np
from PIL import Image
from launch import root, dst


def read(path):
    return json.loads((root / path).read_text(encoding="utf-8-sig"))


def windows(tag, insights=None):
    out = root / tag
    info = read(out / "plan.json")
    plan = info["plan"]
    rows = read(out / "rows.json") if (out / "rows.json").exists() else None
    if insights:
        before, after, active, status = read(out / "restore.json")
        assert before == after and not before[2] and not active["blueprintsWithErrors"]
        assert (
            rows and len(rows) == len(plan) * 220 and not (out / "error.txt").exists()
        )
        assert status["contexts"][0]["mapName"] == "L_TerrainTest"
    log = (root / "forest.log").read_text(encoding="utf-8-sig", errors="replace")
    chunks = re.split(r"LogPython: S59 BW_START_", log)[1:]
    result = []
    sensors = (
        [list(map(float, r)) for r in csv.reader((root / "telemetry.csv").open())]
        if (root / "telemetry.csv").exists()
        else []
    )
    if (root / "more.csv").exists():
        sensors.extend(
            list(map(float, r)) for r in csv.reader((root / "more.csv").open())
        )
    ref = {}
    for chunk in chunks:
        key = chunk.split()[0]
        if not re.fullmatch(tag + r"\d\d", key):
            continue
        j = int(key[-2:])
        view, mode, n = plan[j]
        assert j == len(result)
        match = re.search(
            r"BW_END_"
            + key
            + r" \[([\d.]+),.*?Capture Ended.*?/(Profile\(\d+_\d+\).csv).*?Writing VSM accumulated stats.*?/(VSMStats\(\d+_\d+\).csv)",
            chunk,
            re.S,
        )
        if not match:
            assert not insights, key
            break
        t1 = float(chunk.split("[")[1].split(",")[0])
        t2 = float(match[1])
        freq = [s[2] for s in sensors if t1 <= s[0] <= t2]
        for name, sub in [(match[2], "CSV"), (match[3], "")]:
            if not (out / name).exists():
                shutil.copyfile(dst / "Saved/Profiling" / sub / name, out / name)
        raw = list(
            csv.reader(
                (out / match[2])
                .read_text(encoding="utf-8-sig", errors="replace")
                .splitlines()
            )
        )
        vsm = list(csv.DictReader((out / match[3]).open(encoding="utf-8-sig")))
        assert len(raw) == 93 and raw[0] == raw[-2] and len(vsm) == 20, (
            key,
            len(raw),
            len(vsm),
        )

        def col(name):
            return [float(r[raw[0].index(name)]) for r in raw[1:-2]]

        def med(name):
            return round(st.median(col(name)), 4)

        def pages(name):
            return st.median(int(r[name + "_PAGES"]) for r in vsm)

        img = Image.open(out / (key + ".png")).convert("L")
        assert img.size == (2046, 1280)
        arr = np.asarray(img.resize((384, 240)), dtype=float)
        assert arr.std() > 15
        diff = np.abs(arr - ref.setdefault(view, arr))
        s = read(out / (key + ".json"))
        assert s["data"]["GF_WindTrees"][2] + s["data"]["GF_StaticTrees"][2] == n
        record = dict(
            key=key,
            view=view,
            mode=mode,
            trees=n,
            gpu=med("GPUTime"),
            shadow=med("GPU/ShadowDepths"),
            wind=med("GPU/DynamicWind"),
            p95=sorted(col("GPUTime"))[85],
            frame=med("FrameTime"),
            game=med("GameThreadTime"),
            requested=pages("REQUESTED_THIS_FRAME"),
            invalid=pages("DYNAMIC_INVALIDATED"),
            cached=pages("DYNAMIC_CACHED"),
            overflow=sum(int(r["OVERFLOW_FLAGS"]) != 0 for r in vsm),
            mae=round(float(diff.mean()), 3),
            mhz=st.median(freq) if freq else None,
            watts=round(st.mean([s[4] for s in sensors if t1 <= s[0] <= t2]), 2)
            if freq
            else None,
            niagara=med("GPU/NiagaraGPUSimulation"),
            profile=match[2],
            vsm=match[3],
        )
        if rows:
            a = rows[j * 220 + 80 : j * 220 + 171]
            error = max(
                abs(x - y) for r, f in zip(a, a[1:]) for x, y in zip(r[4], f[2])
            )
            assert error < 0.03 and all(
                abs(r[2][-1] - 40.73488) < 0.001 and r[3] == list(img.size) for r in a
            ), (key, error)
            assert all(abs(q[1] - p[1] - 1 / 30) < 0.0001 for p, q in zip(a, a[1:])), (
                key
            )
            record["error"] = round(error, 6)
        if insights:
            v = insights[key]
            gpu = v["gpu"]
            assert (
                gpu["metric"] == "gpuwork_union" and 87 <= gpu["gpu_frame_count"] <= 93
            ), key
            record.update(
                insights=gpu["gpu_time_ms"]["p50"],
                count=gpu["gpu_frame_count"],
                busy=v["queues"]["queues"][0]["busy_pct"],
                assets=v["assets"]["total_matched"],
                over=gpu["over_budget_count"],
            )
        result.append(record)
        print(
            *(
                record[k]
                for k in (
                    "key",
                    "view",
                    "mode",
                    "trees",
                    "gpu",
                    "shadow",
                    "wind",
                    "p95",
                    "invalid",
                    "overflow",
                    "mae",
                    "mhz",
                )
            )
        )
    if insights:
        assert len(result) == len(plan)
    return result


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for tag in sys.argv[1:]:
            windows(tag)
    else:
        ins = read("windows.json")
        data = [row for tag in ("direct", "reverse") for row in windows(tag, ins)]
        assert len(data) == 44 and len(ins) == 60
        extra = windows("grass", ins)
        assert len(extra) == 16
        (root / "grass.json").write_text(json.dumps(extra, indent=2))
        assert read("grass/plan.json")["light"] == read("direct/plan.json")["light"]
        assert read("direct/plan.json")["light"] == read("reverse/plan.json")["light"]
        assert (
            len({r["profile"] for r in data})
            == len({r["vsm"] for r in data})
            == len(data)
        )
        data += extra
        assert (
            len({r["key"] for r in data})
            == len({r["profile"] for r in data})
            == len({r["vsm"] for r in data})
            == 60
        )
        with (root / "comparison.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        (root / "data.json").write_text(json.dumps(data, indent=2))
        diffs = [abs(x["insights"] - x["gpu"]) for x in data]
        print(
            "diff",
            st.median(diffs),
            max(diffs),
            "totals",
            {
                k: sum(r[k] for r in data)
                for k in ("count", "assets", "over", "overflow")
            },
        )
