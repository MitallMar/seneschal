"""Retrospective test of simplified volumes on frozen poses. All proxies live in RAM."""
from pathlib import Path
import sys
import json
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion import Archive, check, norm, np
from geometry import groups, detect


def axis_distance(p):
    """Distance in mm between elbow–wrist and base of digits–tip segments."""
    _, a, b, c, d = p.transpose(1, 0, 2)

    def point(q, x, y):
        v = y - x
        t = ((q-x)*v).sum(1) / (v*v).sum(1)
        return norm(q - x - v*np.clip(t, 0, 1)[:, None])

    u, v, w = b - a, d - c, c - a
    normal = np.cross(u, v)
    length = norm(normal)
    den = np.where(length > 1e-12, length, 1)
    s = (np.cross(w, v)*normal).sum(-1)/den**2
    t = (np.cross(w, u)*normal).sum(-1)/den**2
    inside = (length > 1e-12) & (s >= 0) & (s <= 1) & (t >= 0) & (t <= 1)
    perp = np.where(inside, np.abs((w*normal).sum(-1))/den, np.inf)
    return 1000*np.minimum.reduce([point(a,c,d), point(b,c,d), point(c,a,b), point(d,a,b), perp])


def shell(data, side, rings, offset=0, segments=8):
    ids, _, _ = data.patch(side)
    rest = data.vertices[ids]
    theta = np.arange(segments) * (2*np.pi / segments) + np.radians(offset)
    xy = np.stack((np.cos(theta), np.zeros_like(theta), np.sin(theta)), axis=1)
    points, weights, faces = [], [], []
    for k, height in enumerate(np.unique(rest[:, 1])[rings]):
        mask = rest[:, 1] == height
        row = rest[mask]
        w = data.weights[ids[mask], 3::4]
        check(np.ptp(w, axis=0).max() < 1e-6, "Weights vary around the ring")
        mid = (row.max(axis=0) + row.min(axis=0)) / 2
        for i, p in enumerate(mid + xy*np.ptp(row, axis=0)/2):
            points.append(p)
            weights.append((w[0, :, None] * np.r_[p, 1.]).ravel())
            if k:
                a = (k-1)*segments + i
                b = (k-1)*segments + (i+1) % segments
                faces.extend([[a,b,b+segments], [a,b+segments,a+segments]])
    return np.array(points, np.float32), np.array(weights, np.float32), np.array(faces)


def compare(expected, marked):
    found, active = set(), set()
    for (name, s), refs in expected.items():
        found.update((name, s, t) for t in refs)
        active.update((name, s, t) for t in marked[name, s])
    clips = lambda items: sorted({i[0] for i in items})
    both = found & active
    def cuts(keys):
        # Use clip-local ticks, do not store a second per-frame log.
        spans = []
        for name, s, k in sorted(keys):
            if spans and spans[-1][:2] == [name, s] and spans[-1][-1]+1 == k:
                spans[-1][-1] = int(k)
            else:
                spans.append([name, s, int(k), int(k)])
        return spans
    return dict(hit=len(both), missed=len(found-active), extra=len(active-found),
                ranges=cuts(active),
                shared_clips=clips(both), missed_clips=sorted(set(clips(found))-set(clips(both))),
                extra_clips=sorted(set(clips(active))-set(clips(found))))


VARIANTS = {"ellipse8": (list(range(12)), 0), "offset8": (list(range(12)), 22.5),
            "sparse8": ([0, 2, 4, 6, 8, 10, 11], 0),
            "joint8": ([0, 3, 4, 5, 6, 7, 11], 0)}


def probe(data):
    result = {}
    for tag in ("Hound02", "Original"):
        expected = {(name, s): {round(r[0]*4) for r in paws[s]}
                    for name, paws in data.cross[tag].items() for s in "LR"}
        matrices = data.mat if tag == "Hound02" else data.original
        distances = {}
        for name, s in expected:
            p, _, _ = data.chain(name, s, tag == "Original")
            distances[name, s] = axis_distance(p)
        d = np.concatenate(list(distances.values()))
        row = result[tag] = dict(samples=len(d), min_mm=float(d.min()), max_mm=float(d.max()))
        for size in (100, 110):
            marked = {key: set(np.flatnonzero(dist < size)) for key, dist in distances.items()}
            outcome = compare(expected, marked)
            del outcome["ranges"]
            row["capsules" + str(size)] = outcome
        for label, args in VARIANTS.items():
            begin = perf_counter()
            marked = {}
            for s in "LR":
                vertices, weights, faces = shell(data, s, *args)
                blocks = groups(vertices, faces)
                check(not list(detect(vertices[None], faces, blocks)), "Proxy crosses at rest")
                for name in data.cross[tag]:
                    start, n = data.clips[name]
                    points = weights @ matrices[start:start+n]
                    marked[name, s] = {k for k, _, _ in detect(points, faces, blocks)}
            row[label] = dict(triangles=len(faces), seconds=round(perf_counter()-begin, 3),
                              **compare(expected, marked))
    return result


if __name__ == "__main__":
    print(json.dumps(probe(Archive(Path(sys.argv[1]))), indent=2))
