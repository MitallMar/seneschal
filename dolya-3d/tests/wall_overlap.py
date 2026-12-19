"""Read Godot wall faces from tests/seams.gd, using only Blender's BVH for QA."""
import sys
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree


def audit(path):
    faces = np.fromfile(path, dtype="<f4").reshape(-1, 3, 3)
    # Omit shared boundaries. This does not detect grazing edge contacts.
    inner = faces * .998 + faces.mean(axis=1, keepdims=True) * .002
    triangles = np.arange(faces.size // 3).reshape(-1, 3)
    tree = BVHTree.FromPolygons(inner.reshape(-1, 3).tolist(),
                                triangles.tolist(), all_triangles=True)
    pairs = [(a, b) for a, b in tree.overlap(tree) if a < b]
    print(path.name, "triangles", len(faces), "intersections", len(pairs), pairs[:4])
    return len(pairs)


if __name__ == "__main__":
    root = Path(sys.argv[sys.argv.index("--") + 1])
    if sum(audit(root / f"profile{i}.bin") for i in range(1, 4)):
        raise ValueError("Overlapping walls")
