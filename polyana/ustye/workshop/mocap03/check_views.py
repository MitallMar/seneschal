"""Check geometry *between* keys without comparing to the expected timing.
Do not use the third view in the solve. Report its reprojection discrepancy separately.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve().parent / "mocap02"))
from common02 import np, arrayfile, cameras, project, read, write, norm, quant


def check(root, tag, case):
    folder = root / "runs" / tag
    d = arrayfile(folder / (case + "-read.npz"))
    angle = read(folder / "metrics.json")["options"].get("angle", 0)
    front = read(folder / "metrics.json")["options"].get("front", 0)
    target = arrayfile(
        root / ("guide30x10" if front else "guide30" if angle else "guide") / (case + ".npz")
    )
    u = d["uv"][:, :, :56]
    ok = d["seen"]
    assert u.shape == (33, 3, 56, 2) and len(target["xyz"]) == 33
    A, b, _ = cameras(384)
    if "A" in target:
        A, b = target["A"], target["b"]
    t = np.ones(33, bool)
    t[[0, 16, 32]] = False
    if read(folder / "metrics.json")["options"].get("control") == "five":
        t[[8, 24]] = False
    ray = np.linalg.pinv(A[:2].reshape(4, 3))
    solved = (u[:, :2] - b[None, :2, None]).transpose(0, 2, 1, 3).reshape(len(u), 56, 4) @ ray.T
    held = norm(project(solved, A, b)[:, 2] - u[:, 2])
    good = ok.all(1) & t[:, None]
    frontside = abs(u[:, 0, :, 1] - u[:, 1, :, 1])
    clean = ok[:, 0] & ok[:, 1] & t[:, None]
    vals = d["direct"]
    multi = t & np.isfinite(vals).all(1)
    # A geometric error here may be motion timing, recognition noise or unequal pose.
    direct_err = 1000 * norm(vals - target["xyz"][:, 18])
    # Dominant view's displacement targets share start/end. Detect first crossing of half range.
    half = d["goal"][16] * 0.5
    over = (d["dx"] * np.sign(half) >= abs(half)) & t

    def where(x):
        k = np.flatnonzero(x)
        return int(k[0]) if len(k) else None

    return dict(
        crossing=where(over),
        command=where((d["goal"] * np.sign(half) >= abs(half)) & t),
        foot_all_views=int(good[:, 18].sum()),
        foot_visible_two=int(multi.sum()),
        foot_held_px=quant(held[good[:, 18], 18]),
        across_views_px=quant(held[good]),
        common_axis_px=quant(frontside[clean]),
        foot_common_axis_px=quant(frontside[clean[:, 18], 18]),
        common_all_count=int(good.sum()),
        foot_target_mm=quant(direct_err[multi]),
        foot_2d_pair=int(clean[:, 18].sum()),
        total=int(t.sum()),
    )


def main(root, tags):
    results = {}
    for tag in tags:
        for case in ("forward", "back"):
            a = check(root, tag, case)
            results[tag + "/" + case] = a
            z = a["foot_held_px"]
            print(
                tag,
                case,
                a["foot_all_views"],
                np.round(z, 2) if z else "-",
                a["foot_visible_two"],
                round(a["foot_target_mm"][1], 2) if a["foot_target_mm"] else "-",
                a["command"],
                a["crossing"],
                flush=True,
            )
    write(root / "views.json", results)


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2:])
