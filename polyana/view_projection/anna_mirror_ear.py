import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
TEX = r"C:\Polyana\Blender\_ref\anna\tripo_head_hd\tex"
N = 4096
z = np.load(TEX + r"\_texels_head4k.npz"); idx, P = z["idx"], z["P"]
EAR = np.array([0.100, 0.044, 0.243]); R = 0.038
MIR = np.array([-1.0, 1.0, 1.0])
right = np.linalg.norm(P - EAR * MIR, axis=1) < R
left = np.linalg.norm(P - EAR, axis=1) < R
print("текселей её левого уха:", int(left.sum()), "| правого:", int(right.sum()))
tree = cKDTree(P[left])
dist, nn = tree.query(P[right] * MIR, k=1)
print("медианное расстояние до левого уха: %.2f мм" % (np.median(dist) * 1000))
src = np.asarray(Image.open(TEX + r"\anna_head_max_v14.png").convert("RGB"), np.float32).reshape(-1,3).copy()
src[idx[right]] = src[idx[left][nn]]
Image.fromarray(src.reshape(N,N,3).astype(np.uint8)).save(TEX + r"\anna_head_max_v15.png")
print("сохранено anna_head_max_v15.png (правое ухо = зеркало левого)")
