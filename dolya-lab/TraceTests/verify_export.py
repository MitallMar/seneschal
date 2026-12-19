"""Check the viewer packet independently of C# and Godot. No project imports."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys
from array import array

if not __debug__:
    raise RuntimeError("Run without -O")


def inspect(file):
    with file.open("rb") as f:
        assert f.read(4) == b"D3V1"
        length, = struct.unpack("<I", f.read(4))
        assert 0 < length < 32_000_000
        packet = json.loads(f.read(length))
        meta = packet["summary"]
        assert meta["schema"] == "dolya.trace/1" and meta["accepted"]
        w, h = meta["w"], meta["h"]
        assert 0 < w*h <= 4_000_000
        base = array("f")
        base.fromfile(f, (w+1)*(h+1)*3)
        if sys.byteorder != "little":
            base.byteswap()
        tiles = f.read(w*h)
        zones = f.read(w*h)
        assert len(zones) == w*h and not f.read(1)
    sites = meta["sites"]
    assert meta["changes"] == sum(s["edit"] != "Original" for s in sites)
    if meta["before"]["pass"]:
        assert not meta["changes"]
        assert meta["before"]["stamp"] == meta["after"]["stamp"]
    totals = [0, 0, 0]
    for phase, key in [("before", "original"), ("after", "final")]:
        data = packet[key]
        report = meta[phase]
        beds = {i: fields for i, *fields in data["beds"]}
        moved = {k: xyz for k, *xyz in data["knots"]}
        assert all(not zones[i] and tiles[i] == 1 for i in beds)
        assert all(0 <= k < (w+1)*(h+1) for k in moved)
        assert not data["cuts"] or len(data["cuts"]) == len(report["trips"])

        def xyz(k):
            if k in moved:
                return moved[k]
            return base[k*3:k*3+3]

        def bed(i):
            return beds.get(i, (tiles[i], -4 if tiles[i] == 2 else 0, None, -.28, False, 0, 0))

        def corners(i):
            k = i+i//w
            return [xyz(k+d) for d in (0, 1, w+2, w+1)]

        for trip in report["trips"]:
            if phase == "after":
                assert trip["reason"] == "ok" and len(trip["paths"]) >= trip["need"]
                if trip["needGalleries"]:
                    assert trip["galleries"] >= trip["needGalleries"]
            cargo = trip["profile"] == "cargo"
            height, wade, width = (1.95, .35, .88) if cargo else (1.85, .55, .65)
            up, down = (.48, .58) if cargo else (.60, .75)
            for path_id, path in enumerate(trip["paths"]):
                cells = path["cells"]
                assert cells[0] == meta["marks"][trip["from"]]
                assert cells[-1] == meta["marks"][trip["to"]]
                assert len(cells) == len(set(cells))
                assert (path_id == 0) == (not path["witnesses"])
                assert sum(path["crossings"]) == len(cells)-1
                totals[0] += 1
                totals[1] += len(cells)-1
                centres = []
                for i in cells:
                    assert 0 <= i < w*h
                    mat, lift, roof, water, deck, _, _ = bed(i)
                    assert deck or mat in (1, 2)
                    v = corners(i)
                    x, y, z = (sum(pair)*.5 for pair in zip(v[0], v[2]))
                    centres.append((x, y+lift, z))
                    if roof is not None:
                        assert roof-max(p[1] for p in v)-lift >= height-1e-4
                    if mat == 2 and not deck:
                        assert water-min(p[1] for p in v)-lift <= wade+1e-4
                    for p, q in zip(v, v[1:]+v[:1]):
                        dx, dz = q[0]-p[0], q[2]-p[2]
                        clearance = (dx*(z-p[2])-dz*(x-p[0]))/math.hypot(dx, dz)
                        assert clearance >= width/2-1e-4

                metres = 0
                ropes = 0
                for n, (a, b) in enumerate(zip(cells, cells[1:])):
                    assert abs(a%w-b%w)+abs(a//w-b//w) == 1
                    lo = min(a, b)
                    k = lo+lo//w
                    if abs(a-b) == 1:
                        ends, access = (xyz(k+1), xyz(k+w+2)), bed(lo)[5]
                    else:
                        ends, access = (xyz(k+w+1), xyz(k+w+2)), bed(lo)[6]
                    x, y, z = (sum(pair)*.5 for pair in zip(*ends))
                    c, d = centres[n:n+2]
                    p, q = (x, y+bed(a)[1], z), (x, y+bed(b)[1], z)
                    rise = abs(p[1]-q[1])
                    if rise > (.22 if cargo else .25)+1e-4:
                        assert access in (1, 2, 3)
                        if access == 1:
                            assert rise <= 12.0001
                            ropes += 1
                        if access == 2:
                            assert not cargo and rise <= 3.0001
                    for start, end in [(c,p),(q,d)]:
                        run = math.hypot(start[0]-end[0], start[2]-end[2])
                        assert -down*run-1e-4 <= end[1]-start[1] <= up*run+1e-4
                    metres += math.dist(c, p)+rise+math.dist(q, d)
                assert abs(metres-path["length"]) < .02+len(cells)*.0001
                assert ropes == path["crossings"][meta["actions"].index("Rope")]
                totals[2] += ropes
    print(file.name, meta["seed"], "paths, steps, rope transitions", totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+", type=Path)
    for name in parser.parse_args().files:
        inspect(name)
