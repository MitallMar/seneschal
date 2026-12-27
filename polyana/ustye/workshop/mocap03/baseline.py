"""Direct interpolation on the known rig with the same three or five key poses.
This control has access to 3D poses and is not an image recognizer.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from guide import poses
from common02 import np, rig_at, norm, quant, tr, write
from scipy.spatial.transform import Rotation, Slerp


def main(root, src):
    rig = rig_at(src)
    stats = {}
    for sign, label in [(1, "forward"), (-1, "back")]:
        G, P = poses(rig, sign)
        target = rig.points(G, P)
        local = tr(G[:, rig.parent[1:]]) @ G[:, 1:]
        t = np.arange(len(G))
        for keys in (3, 5):
            ix = np.linspace(0, 32, keys).astype(int)
            active = np.ones(len(t), bool)
            active[ix] = False
            g = np.broadcast_to(rig.G, G.shape).copy()
            p = np.broadcast_to(rig.P, P.shape).copy()
            for j in range(1, 32):
                parent = rig.parent[j]
                q = Slerp(ix, Rotation.from_matrix(local[ix, j - 1]))(t).as_matrix()
                g[:, j] = g[:, parent] @ q
                p[:, j] = p[:, parent] + g[:, parent] @ tr(rig.G[parent]) @ (rig.P[j] - rig.P[parent])
            xyz = rig.points(g, p)
            error = norm(xyz - target) * 1000
            assert np.max(error[ix]) < 0.01
            stats[f"{label}/{keys}"] = quant(error[active, 18])
    print("SLERP_OK", stats)
    write(root / "baseline.json", stats)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
