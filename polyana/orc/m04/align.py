"""Smart and donor similarity fits. Coordinates are x, forward (-Y), up in study mm."""

from geom import X, G
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

assert np.array_equal(G, np.load("groups.npy"))
v, t = np.load("anna.npz").values()
A = coo_matrix((np.ones(t.size), (t.ravel(), np.roll(t, 1, 1).ravel())), shape=(len(v),) * 2)
_, parts = connected_components(A, directed=False)
skin = np.bincount(parts).argmax()
t = t[parts[t[:, 0]] == skin]
assert (parts == skin).sum() == 22808

# Frontal axes, centre between anterior eye poles fixed. Fit a single scalar
# using eye and cheek widths, menton drop, crown rise and eye-to-occiput depth.
eye = np.array([0.0, 69.0, 156.0])
oa = np.array([5.0, 100.0, 254.0])
os = np.array([0.0, 73.5, 201.5])
sa = 0.8
src = np.array([81.0, 182.0, 159.5, 98.5, 188.5])
dst = sa * np.array([79.0, 172.0, 129.0, 138.7, 233.8])
ss = (dst @ src) / (src @ src)


def affine(scale, p):
    m = np.eye(4)
    m[:3, :3] *= scale
    m[:3, 3] = eye - p * scale
    return m


S = (X - os) * ss + eye
np.save("S.npy", S)
anna = (v - oa) * sa + eye
np.savez("donor.npz", v=anna, t=t, smart=affine(ss, os), anna=affine(sa, oa))
print("Smart", affine(ss, os), "Anna", affine(sa, oa))
print("S bounds", S.min(0), S.max(0))
