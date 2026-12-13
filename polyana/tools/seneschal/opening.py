"""Проба Manifold. Блок стены с прямоугольным проходом, размеры в метрах."""
from argparse import ArgumentParser
from pathlib import Path
from math import isclose, isfinite
from manifold3d import Manifold, Error

parser = ArgumentParser(description=__doc__)
parser.add_argument("obj", type=Path)
parser.add_argument("--wall", type=float, nargs=3, default=(4, 1, 3))
parser.add_argument("--opening", type=float, nargs=2, default=(1, 2))
args = parser.parse_args()
w, d, h = args.wall
x, z = args.opening
if not all(isfinite(a) and a > 0 for a in (w,d,h,x,z)) or x >= w or z >= h:
    parser.error("Нужны положительные размеры, проход уже и ниже стены")
solid = Manifold.cube((w, d, h)) - Manifold.cube((x, 3*d, 2*z)).translate(((w-x)/2, -d, -z))
if solid.status() != Error.NoError or not isclose(solid.volume(), (w*h-x*z)*d, rel_tol=1e-6):
    raise ValueError("Проверьте объём и геометрию")
mesh = solid.to_mesh64()
with args.obj.open("x", encoding="ascii") as f:
    for a,b,c in mesh.vert_properties[:, :3]:
        print("v", a,b,c, file=f)
    for i,j,k in mesh.tri_verts:
        print("f", int(i)+1, int(j)+1, int(k)+1, file=f)
print("OK", solid.num_tri(), "triangles", solid.volume(), "m3")
