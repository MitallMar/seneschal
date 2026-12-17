from pathlib import Path
import cv2, numpy as np, runpy

build = runpy.run_path(str(Path(__file__).resolve().parents[2] / "gf_ripple_spawn.py"))[
    "build"
]
root = Path("Copy/Saved")
src = Path("C:/Polyana/Export/_scripts/gf_ripple_heights")
installed = np.fromfile(root / "spawn.bgra", "u1").reshape(256, 512, 4)
assert np.array_equal(
    installed, cv2.imread("C:/Polyana/Export/Terrain/T_GF_RippleSpawn.png", -1)
)
y, x = np.mgrid[:256, :512]
for name, n in [("old", 1024), ("olive", 2048)]:
    data = np.fromfile(root / (name + ".g8"), "u1").reshape(n, n)
    cv2.imwrite(name + ".png", data)
    a = build(str(src) + ".bin", str(src) + ".json", name + ".png", name + "Spawn.png")
    out = cv2.imread(name + "Spawn.png", -1)
    if name == "old":
        assert np.array_equal(out[:, :, 1], installed[:, :, 1])
        print(
            "R difference count", np.count_nonzero(out[:, :, 2] != installed[:, :, 2])
        )
    u = (((x + 0.5) / 512 * 5600 + 1200) / 8000 * n - 0.5).astype("f")
    v = (((y + 0.5) / 256 * 2800 + 4800) / 8000 * n - 0.5).astype("f")
    duck = cv2.remap(data, u, v, cv2.INTER_LINEAR) > 255 * 0.45
    weights = installed[:, :, 2] / 255.0
    print(
        name,
        a,
        duck.sum(),
        "weights on dense",
        weights[duck].sum() / weights.sum(),
        "strong on dense",
        (duck & (weights > 0.5)).sum(),
        "total strong",
        (weights > 0.5).sum(),
    )
