"""Offline C1 acceptance checks. Requires the original frames (not the encoded movies)."""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

root = Path(sys.argv[1])
p = root / "cache/honey"
dest = root / "results"
report = {}


def im(n):
    a = cv.imread(str(p / (n + ".png")))
    if a is None:
        raise FileNotFoundError(n)
    return a


def gray(f):
    return cv.cvtColor(f, cv.COLOR_BGR2GRAY)


def data(n):
    return np.array(json.loads((p / n / "drivers.json").read_text()))


def sheet(n, a):
    assert cv.imwrite(str(dest / ("Anna_C1_" + n + ".png")), a)


def diff(a, b):
    return cv.absdiff(a, b).max(axis=2)


def components(mask):
    return cv.connectedComponentsWithStats(mask.astype("uint8"))


ref = im("../eyes/before/front_0_0")
new = im("final/front_0_0")
old = im("../eyes/color/t6_0_0")
alt = im("../amber/color/t9_0_0")
sheet(
    "Honey_compare",
    np.vstack(
        [
            np.hstack([a[170:480, 80:690], a[170:480, 1110:1720]])
            for a in [old, new, alt]
        ]
    ),
)
sheet("Honey_AB", np.vstack([a[85:535] for a in [ref, new]]))
iris = []
for x, y in [(390, 331), (1403, 340)]:

    def glint(a, x=x, y=y):
        s = gray(a[y - 64 : y - 14, x - 98 : x + 6])
        _, _, st, c = components(cv.GaussianBlur(s, (5, 5), 1) > 160)
        return c[1 + st[1:, 4].argmax()]

    def honey(a, x=x, y=y):
        crop = gray(a[y + 24 : y + 62, x - 46 : x + 46])
        return float(np.mean(crop))

    pupil = gray(new[y - 27 : y + 28, x - 60 : x + 60])
    _, l, st, c = components(cv.GaussianBlur(pupil, (5, 5), 1) < 24)
    k = l[27, 60]
    assert k > 0
    # Approximate iris footprint by contiguous appearance change. Includes a soft limbus.
    band = cv.absdiff(ref, new).mean(2).astype("f")
    _, _, stats, _ = components(
        cv.GaussianBlur(band[:, x - 175 : x + 175], (7, 7), 1.6) > 12
    )
    diameter = int(stats[1 + stats[1:, 4].argmax(), 2])
    iris.append(
        {
            "pupil_wh_px": st[k, 2:4].tolist(),
            "bridge_px": int((l[:, 60] == k).sum()),
            "footprint_px": diameter,
            "fraction": round(float(st[k, 2]) / diameter, 3),
            "glint_shift_px": round(float(np.linalg.norm(glint(new) - glint(ref))), 3),
            "lower_iris_luma_change_pct": round(100 * (honey(new) / honey(old) - 1), 2),
        }
    )
report["iris_screen_left_right"] = iris
report["exposed_pixels"] = {}
for folder in ("../eyes", "../amber", "."):
    counts = []
    for n in (0, 52, 180, 291):
        mask = diff(*[im(f"{folder}/mask/{k}_0_{n}") for k in ("matte", "empty")]) > 10
        counts.append([int(mask[:, :900].sum()), int(mask[:, 900:].sum())])
    report["exposed_pixels"][folder] = counts
assert report["exposed_pixels"]["."][1::2] == [[0, 0], [0, 0]]
report["seams"] = {}


def seam(a):
    def view(name):
        return im(f"../eyes/detail/{name}_{a}_0").astype("f")

    b = view("body")
    color = view("albedo")
    # Retain only exposed skin on both sides. Exclude shirt edges.
    mask = b[:, :, 2] > 45
    y = mask.argmax(axis=0)
    x = np.arange(len(y))
    ok = (y > 35) & (y < 644) & (x > 220) & (x < 1580)
    x = x[ok]
    y = y[ok]
    ok = np.ones_like(y, bool)
    for d in (-26, -3, 3, 26):
        col = color[y + d, x]
        ok &= col[:, 2] - col[:, 0] > 35
    ok &= np.abs(np.gradient(y.astype(float))) < 1.5
    x = x[ok]
    y = y[ok]
    info = report["seams"][str(a)] = {"columns": len(y)}
    for tag in ["albedo", "soft", "side", "normal"]:
        if not len(y):
            continue
        f = cv.GaussianBlur(view(tag), (5, 5), 0.9)

        def cross(d, f=f):
            return np.abs(f[y + d - 3, x] - f[y + d + 3, x]).mean(1)

        mid = cross(0)
        adj = np.r_[cross(-17), cross(17)]
        info[tag] = {
            "cross_p50_p95": np.round(np.percentile(mid, [50, 95]), 2).tolist(),
            "nearby_p50_p95": np.round(np.percentile(adj, [50, 95]), 2).tolist(),
        }


for a in [0, -65, 65, 135]:
    seam(a)
skin = []
mouth = []
for a in [0, 35]:
    for frame in [0, 180]:
        a2, a4 = [
            im(f"../eyes/detail/cheek{i}_{a}_{frame}").astype("f") for i in [2, 4]
        ]
        assert np.mean(np.abs(a2 - a4)) < 4
        l, h = [im(f"../eyes/detail/{i}_{a}_{frame}") for i in ["lips", "hidden"]]
        delta = diff(l, h) > 30
        mouth.append([a, frame, int(delta.sum()), int(delta.sum(0).max())])
        pair = []
        for r in [np.s_[115:360, 380:680], np.s_[270:510, 855:1235]]:
            z = []
            for image in [a2, a4]:
                g = gray(image[r])
                z.append(
                    np.std(
                        cv.GaussianBlur(g, (0, 0), 1.2) - cv.GaussianBlur(g, (0, 0), 4)
                    )
                )
            pair.append(round(100 * float(z[1] / z[0] - 1), 2))
        skin.append([a, frame, *pair])
report["skin_4k_bandpass_gain_pct"] = skin
report["teeth_slot_diff_count_max_height"] = mouth
sheet(
    "Honey_lips",
    np.vstack(
        [
            cv.resize(
                im("../eyes/audit/lips_" + s), (1250, 472), interpolation=cv.INTER_AREA
            )
            for s in ["0_0", "0_180", "35_180"]
        ]
    ),
)
sheet(
    "Honey_neck",
    np.vstack(
        [
            np.hstack(
                [
                    cv.resize(
                        im(f"../eyes/audit/{tag}_{a}_0"),
                        (720, 272),
                        interpolation=cv.INTER_AREA,
                    )
                    for tag in ["soft", "side"]
                ]
            )
            for a in (0, -65, 65, 135)
        ]
    ),
)
sheet(
    "Honey_skin",
    np.vstack(
        [
            np.hstack(
                [im(f"../eyes/detail/cheek{k}_{a}_0")[80:600, 320:1090] for k in (2, 4)]
            )
            for a in (0, 35)
        ]
    ),
)

gaze = data("gaze")
report["gaze_minmax_deg"] = [
    [float(gaze[:, i].min()), float(gaze[:, i].max())] for i in [8, 14]
]
sheet(
    "Honey_gaze",
    np.vstack(
        [
            np.hstack(
                [
                    cv.resize(
                        im(f"gaze/look_{b}_{n}")[190:480, 150:1650],
                        (720, 140),
                        interpolation=cv.INTER_AREA,
                    )
                    for b in (-35, 0, 35)
                ]
            )
            for n in (30, 90, 52, 150, 180, 210, 270, 291, 330)
        ]
    ),
)
d = data("clip")
b = data("../lids/frames")
assert len(d) == 360 and np.array_equal(d[:, 0], np.arange(360))
assert np.all(d[:, 42] == 1)
report["max_smile_change"] = float(abs(b[:, 1] - d[:, 1]).max())
report["blink_peak_before_after"] = [
    [float(z[:100, 2].max()), float(z[250:, 2].max())] for z in [b, d]
]
report["lip_change_mm"] = float(
    np.linalg.norm(d[:, 3:6] - b[:, 3:6], axis=1).max() * 10
)
report["corner_excursion_mm"] = [
    float(10 * np.linalg.norm(d[180, i : i + 3] - d[0, i : i + 3])) for i in (3, 33)
]
report["neutral_motion_mm"] = [
    float(10 * np.linalg.norm(np.ptp(d[:84, i : i + 3], axis=0))) for i in (3, 33)
]
report["eyelid_rotation_range_deg"] = np.ptp(d[:, [18, 24]], axis=0).tolist()
report["ear_width_px"] = []
raw = []
mouth_frames = []
for i in range(360):
    f = im(f"clip/{i:03}")
    assert f.shape[:2] == (900, 900)
    raw.append(f[392:450, 280:625].copy())
    mouth_frames.append(gray(f[550:700, 295:605]))
    x = np.where(f[360:495, :, 2] > 65)[1]
    report["ear_width_px"].append(int(x.max() - x.min() + 1))
report["ear_width_px"] = [min(report["ear_width_px"]), max(report["ear_width_px"])]
diffs = np.abs(np.diff(np.array(mouth_frames, dtype="f")[::2], axis=0)).mean((1, 2))
report["mouth_step_peak_30hz"] = float(diffs.max())
flow = []
for a, b in zip(mouth_frames[:84:2], mouth_frames[2:86:2]):
    points = cv.goodFeaturesToTrack(cv.GaussianBlur(a, (5, 5), 1.2), 80, 0.03, 6)
    q, ok, _ = cv.calcOpticalFlowPyrLK(a, b, points, None, winSize=(23, 23), maxLevel=2)
    flow.append(float(np.median(np.linalg.norm((q - points)[ok > 0], axis=1))))
report["lip_flow_p95_px"] = float(np.percentile(flow, 95))
report["pupil_tests"] = []
for x, y in [(341, 419), (552, 421)]:
    stack = np.stack(
        [gray(v[y - 392 - 7 : y - 392 + 8, x - 280 - 16 : x - 280 + 17]) for v in raw]
    )
    for th in [30, 35, 40]:
        counts = []
        for f, a in enumerate(stack):
            n, l, st, c = components(cv.GaussianBlur(a, (3, 3), 0.55) < th)
            valid = [
                i
                for i in range(1, n)
                if st[i, 4] >= 8 and 5 < c[i, 0] < 28 and abs(c[i, 1] - 7) < 5
            ]
            counts.append(len(valid))
        z = np.array(counts)
        report["pupil_tests"].append(
            {
                "x": x,
                "threshold": th,
                "open_frames": int((d[:, 2] <= 0.22).sum()),
                "open_exceptions": np.where((z != 1) & (d[:, 2] <= 0.22))[0].tolist(),
                "blink_multi": np.where((z > 1) & (d[:, 2] > 0.22))[0].tolist(),
            }
        )
sheet(
    "Honey_blinks",
    np.vstack(
        [
            np.hstack(raw[n : n + 3])
            for n in list(range(44, 65, 3)) + list(range(282, 306, 3))
        ]
    ),
)
assert report["max_smile_change"] < 1e-6 and report["lip_change_mm"] < 0.001
assert all(q["glint_shift_px"] < 2 and 0.32 < q["fraction"] < 0.42 for q in iris)
(dest / "honey_check.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=1))
