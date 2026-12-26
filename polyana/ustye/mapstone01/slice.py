"""Extract a locked, rectangular window of Strata LYR2 for the Godot experiment."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from collections import Counter, deque

SOURCE = "542dc5f5425e6bb5b57344667722a9f27d93d3ec6959aa7a80d40a8a4f935881"
X, Y, W, H = 381, 522, 28, 38
D = (1, 960, -1, -960)


def require(ok, name):
    if not ok:
        raise ValueError(name)


def extract(raw):
    require(raw[:4] == b"LYR2", "bad signature")
    start = 8 + struct.unpack_from("<I", raw, 4)[0]
    meta = json.loads(raw[8:start])
    require((meta["schema"], meta["w"], meta["h"], meta["step"], meta["seed"], meta["depth"]) ==
            ("dolya.layers/2", 960, 640, 2.5, 3262, 1), "different grid")
    require(len(meta["frames"]) == 1 and meta["frames"][0]["epoch"] == 0, "unexpected epoch")
    n = meta["w"] * meta["h"]
    require(len(raw) == start + 4*n, "packet size")
    # Keep both nibbles, including steps crossing the clip. Godot confines queries to the clip.
    indices = [y*960 + x for y in range(Y, Y+H) for x in range(X, X+W)]
    area = set(indices)
    mat, elev, bits = (raw[start+k*n:start+(k+1)*n] for k in (1, 2, 3))
    require(Counter(mat[i] for i in indices) == {0: 664, 1: 322, 2: 78}, "terrain counts")
    for mode in (0, 4):
        for i in indices:
            for k, step in enumerate(D):
                ok = bool(bits[i] & (1 << (mode+k)))
                require(ok == (mat[i] == mat[i+step] == 1), f"link {i} {k} {mode}")
    require(hashlib.sha256(raw).hexdigest() == SOURCE, "unexpected SHA-256")
    # Independent reference, traversing the original full-size arrays.
    def bfs(x, y):
        initial = y*960 + x
        queue = deque([initial])
        distance = {initial: 0}
        while queue:
            i = queue.popleft()
            for k, step in enumerate(D):
                j = i + step
                if j in area and bits[i] & (16 << k) and j not in distance:
                    queue.append(j)
                    distance[j] = distance[i]+1
        return distance
    ref = bfs(395, 543)
    require(len(ref) == 322, "isolated floor")
    inside = sum((i+d in area) and (bits[i] >> k & 1) for i in area for k,d in enumerate(D))
    result = dict(origin=[X, Y], size=[W, H], step=meta["step"], seed=meta["seed"], depth=1,
                  epoch=0, sha256=SOURCE, stamp=meta["frames"][0]["stamp"], edges=inside,
                  detour=ref[542*960+396], land=len(ref), mat=[mat[i] for i in indices],
                  dm=[elev[i]-96 for i in indices], links=[bits[i] for i in indices])
    print("LYR2", result["stamp"], "edges", inside, "A-B", result["detour"], "steps")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    packet = args.source.read_bytes()
    data = extract(packet)
    damaged = bytearray(packet)
    damaged[-960*640+543*960+395] ^= 16
    try:
        extract(damaged)
    except ValueError as exc:
        require(str(exc).startswith("link "), "wrong rejection")
        print("Damaged cargo link rejected", exc)
    else:
        raise ValueError("missed corrupt link")
    with args.target.open("x", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))
