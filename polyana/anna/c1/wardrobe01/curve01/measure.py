from pathlib import Path
import numpy as np, sys


def section(p, t, z):
    a = p[t].reshape(-1, 3)
    b = p[t[:, [1, 2, 0]]].reshape(-1, 3)
    k = (a[:, 2] < z) & (b[:, 2] >= z)
    v = b[k] - a[k]
    return a[k] + v * ((z - a[k, 2]) / v[:, 2])[:, None]


for label in "STU":
    d = np.load(Path(sys.argv[1], label + ".npz"))
    for k, z in [
        ("Body", 119),
        ("Tunic", 119),
        ("Body", 90),
        ("Trousers", 90),
    ]:
        q = section(d[k], d[k + "_t"], z)
        q = q[np.abs(q[:, 0]) < 25]
        if z != 132:
            print(label, k, z, np.ptp(q[:, 0]).round(2), -q[:, 1].min().round(2))
    for k in ["Body", "Tunic"]:
        p = d[k]
        m = (abs(p[:, 0]) < 15) & (p[:, 2] > 122) & (p[:, 2] < 142)
        print(k, "outermost", p[m][p[m][:, 1].argmin()].round(2))
