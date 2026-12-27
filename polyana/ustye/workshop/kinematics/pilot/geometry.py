"""Second detector for the archived forepaw patch. NumPy only, no Blender BVH."""
from pathlib import Path
import sys
import json
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion import Archive, check, np


def dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def through(a, b):
    """Does an open edge of triangle a pierce the interior of b? Double precision."""
    p, q, r = b.transpose(1, 0, 2)
    normal = np.cross(q - p, r - p)
    signed = dot(a - p[:, None], normal[:, None])
    out = np.zeros(len(a), dtype=bool)
    for i, j in ((0, 1), (1, 2), (2, 0)):
        ix = np.flatnonzero((signed[:, i]*signed[:, j] < 0) & ~out)
        if not len(ix):
            continue
        t = signed[ix, i] / (signed[ix, i] - signed[ix, j])
        hit = a[ix, i] + t[:, None]*(a[ix, j] - a[ix, i])
        # Each oriented triangle edge must see the point on the interior side.
        v = b[ix]
        margins = dot(np.cross(np.roll(v, -1, axis=1) - v, hit[:, None] - v), normal[ix, None])
        out[ix] = margins.min(axis=1) > 1e-7*dot(normal[ix], normal[ix])
    return out


def overlaps(lo, hi, i, j):
    return ((lo[i] <= hi[j]) & (lo[j] <= hi[i])).all(axis=-1)


def groups(vertices, faces):
    # Adjacent groups in rest space accelerate broad phase only. Refit at each pose.
    centers = vertices[faces].mean(axis=1)
    def split(ids):
        if len(ids) <= 8:
            return [ids]
        x = centers[ids]
        ids = ids[x[:, np.ptp(x, axis=0).argmax()].argsort()]
        return split(ids[:len(ids)//2]) + split(ids[len(ids)//2:])
    blocks = split(np.arange(len(faces)))
    k = max(map(len, blocks))
    return np.array([np.pad(ids, (0, k-len(ids)), constant_values=len(faces)) for ids in blocks])


def detect(points, faces, blocks):
    # Check every unordered, non-adjacent pair once, including pairs in the same block.
    n = len(faces)
    valid = np.triu(np.ones((n+1, n+1), bool), 1)
    valid[:, n] = False
    for v in np.unique(faces):
        ids = np.where((faces == v).any(axis=1))[0]
        valid[np.ix_(ids, ids)] = False
    i, j = np.triu_indices(len(blocks))
    u = np.repeat(blocks[i], blocks.shape[1], axis=1)
    v = np.tile(blocks[j], (1, blocks.shape[1]))
    a, b = np.minimum(u, v), np.maximum(u, v)
    keep = valid[a, b] & ((i != j)[:, None] | (u < v))
    check(keep.sum() == valid.sum(), "Incomplete group coverage")
    for start in range(0, len(points), 32):
        tri = points[start:start+32, faces]
        lo, hi = tri.min(axis=2), tri.max(axis=2)
        bb_lo = np.pad(lo, ((0, 0), (0, 1), (0, 0)), constant_values=np.inf)[:, blocks].min(axis=2)
        bb_hi = np.pad(hi, ((0, 0), (0, 1), (0, 0)), constant_values=-np.inf)[:, blocks].max(axis=2)
        ticks, gr = np.nonzero(((bb_lo[:, i] <= bb_hi[:, j]) & (bb_lo[:, j] <= bb_hi[:, i])).all(axis=2))
        rows, cols = np.nonzero(keep[gr])
        t, x, y = ticks[rows], a[gr[rows], cols], b[gr[rows], cols]
        ok = overlaps(lo, hi, (t, x), (t, y))
        t, x, y = t[ok], x[ok], y[ok]
        first, second = tri[t, x].astype(float), tri[t, y].astype(float)
        inside = through(first, second) | through(second, first)
        yield from zip((start+t[inside]).tolist(), x[inside].tolist(), y[inside].tolist())


def recount(data):
    summary = {}
    for tag in ("Hound02", "Original"):
        begin = perf_counter()
        stats = dict(samples=0, positive=0, missing=0, extra=0, different_counts=0,
                     unconfirmed_pairs=0, peak_difference=0, lower=0, upper=0, mixed=0)
        examples = []
        for s in "LR":
            ids, faces, source = data.patch(s)
            heights = np.rint(data.vertices[ids[faces], 1].min(axis=1)*1000)
            index = {tuple(f): i for i, f in enumerate(source)}
            blocks = groups(data.vertices[ids], faces)
            check(not list(detect(data.vertices[None, ids], faces, blocks)), "Rest collision")
            arrays = data.mat if tag == "Hound02" else data.original
            for name, paws in data.cross[tag].items():
                start, n = data.clips[name]
                expected = {round(f*4): (count, index[tuple(a)], index[tuple(b)])
                            for f, count, a, b in paws[s]}
                got = {}
                points = data.weights[ids] @ arrays[start:start+n]
                for k, i, j in detect(points, faces, blocks):
                    got.setdefault(k, set()).add((i, j))
                stats["samples"] += n
                stats["positive"] += len(got)
                stats["missing"] += len(expected.keys() - got.keys())
                stats["extra"] += len(got.keys() - expected.keys())
                for k in sorted(expected.keys() | got.keys()):
                    count, i, j = expected.get(k, (0, None, None))
                    pairs = got.get(k, set())
                    if pairs:
                        zones = {min(heights[a], heights[b]) < 119 for a, b in pairs}
                        stats["mixed" if len(zones) > 1 else "lower" if True in zones else "upper"] += 1
                    stats["unconfirmed_pairs"] += int(bool(count) and (i, j) not in pairs)
                    if len(pairs) != count:
                        stats["different_counts"] += 1
                        stats["peak_difference"] = max(stats["peak_difference"], abs(count - len(pairs)))
                        if len(examples) < 4:
                            examples.append([name, s, k/4, count, len(pairs)])
        summary[tag] = dict(stats, examples=examples, seconds=round(perf_counter()-begin, 3))
    return summary


if __name__ == "__main__":
    result = recount(Archive(Path(sys.argv[1])))
    print(json.dumps(result, indent=2))
    if any(v[k] for v in result.values() for k in ("missing", "extra", "unconfirmed_pairs", "different_counts", "mixed")):
        sys.exit(1)
