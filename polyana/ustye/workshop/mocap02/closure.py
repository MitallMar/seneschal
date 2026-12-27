"""Second, explicitly post-capture delivery. Join captured endpoints in the
parent's local coordinates. Uses only named states and root routes from the books.
No source joint coordinates or curves are read by the endpoint fitter.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import np, read, write, arrayfile, rig_at, pose_path, mv, tr, digest, CLIPS, save, norm
from transfer import export
from bundle import Model, so3, log3
from collections import defaultdict
from audit02 import Review
from asymmetry import decision


def names():
    for ver, clip in [("v10", "run")] + [("v11", k) for k in CLIPS]:
        yield ver, clip, clip + ver if clip == "run" else clip


def routes_only(base):
    routes = {}
    for ver, c, key in names():
        data = read(base / ver / "motion.json")["clips"][c]
        routes[key] = {k: data[k] for k in ("root", "states", "loop")}
    write(base / "trials/paths.json", routes)


def consensus(rig, poses, paths):
    # Every repeating gait keeps its own socket. Nonrepeating actions can
    # connect to the common stationary pose. No blending between gait versions.
    classes = defaultdict(list)
    local = {}
    for key, (G, P) in poses.items():
        R, _ = pose_path(paths[key], len(P))
        g, p = G.copy(), P.copy()
        g[:, 1:] = tr(R[:, None]) @ G[:, 1:]
        p[:, 1:] = mv(tr(R[:, None]), P[:, 1:])
        local[key] = (g, p)
        for ix, st in zip((0, -1), paths[key]["states"]):
            node = "standing" if st == "stand" else key if paths[key]["loop"] else key + str(ix)
            classes[node].append((key, ix))
    for group in classes.values():
        if len(group) < 2:
            continue
        samples = np.stack([local[k][0][i] for k, i in group])
        U, _, V = np.linalg.svd(samples.sum(0))
        aim = U @ V
        assert np.min(np.linalg.det(aim)) > 0.9999
        centre = np.mean([local[k][1][i] for k, i in group], 0)
        for k, i in group:
            G, P = local[k]
            angle = log3(aim @ tr(G[i]))
            delta = centre - P[i]
            assert norm(delta).max() < 0.05 and norm(angle).max() < np.deg2rad(40)
            for s, weight in enumerate((1.0, 0.65, 0.24, 0.05)):
                j = s if i == 0 else -1 - s
                P[j] += weight * delta
                G[j] = so3(weight * angle) @ G[j]
    for k, (g, p) in local.items():
        # Reconstruct the welded children exactly after averaging freely moving sockets.
        local[k] = Model(rig, g, p).state()
    return local


def assemble(base):
    paths = read(base / "trials/paths.json")
    lib = read(base / "Stand/data/index.json")
    poses = {}
    records = {}
    for ver, clip, key in names():
        rec = lib[ver]["cases"]["trio"][clip]
        d = arrayfile(base / "sealed/solve/trio" / rec["solve"] / "edge.npz")
        assert str(d["obs"]) == rec["id"]
        poses[key] = (d["G"], d["P"])
        records[key] = rec
    solved = consensus(rig_at(base), poses, paths)
    for k, (g, p) in solved.items():
        save(base / "trials/linked" / (k + ".npz"), G=g, P=p, obs=records[k]["id"])
    export(base, "trio", "edge", solved)
    write(base / "Assembly/routes.json", paths)


class Linked(Review):
    def matrices(self, key):
        if "/linked/" in key:
            ver, _, clip, _ = key.split("/")
            label = clip + ver if clip == "run" else clip
            start, n = self.block["clips"][label]
            return self.new[start : start + n]
        return super().matrices(key)


def check(base, archive, trial, log):
    game = base / "logs" / read(base / "trials/coverage.json")["game"]
    rev = Linked(base, archive, trial, game)
    rev.block = read(log / "skin.json")
    rev.new = np.fromfile(log / "skin.bin", "<f4").reshape(-1, 32, 4, 3)
    assert rev.names == rev.block["names"] and len(rev.new) == 1346
    result = dict(log=log.name, glb=digest(base / "Assembly/Hound/Hound.glb"), clips={}, connections={})
    assert result["glb"] == read(base / "Assembly/takes.json")["glb"]
    seq = {}
    for ver, clip, k in names():
        f = base / "trials/linked" / (k + ".npz")
        ref = rev.native(ver, clip)[0]
        data, stats = rev.audit(ver + "/linked/" + clip + "/export", ref, assembled=arrayfile(f))
        seq[k] = data
        save(base / "measure/linked" / (k + ".npz"), **data)
        old = arrayfile(base / "measure" / ver / clip / "trio/edge.npz")
        stats["vs_capture_mm"] = float(norm(data["arms"] - old["arms"]).max() * 1000)
        stats["signs_changed"] = int(np.count_nonzero(data["flags"] != old["flags"]))
        result["clips"][k] = stats
        print(
            k,
            "p95, drift, flags",
            round(stats["centres"][1], 3),
            round(stats["drift_mm"], 3),
            stats["signs_changed"],
        )
    result["comparison"] = decision(
        seq["runv10"], seq["runv11"], rev.native("v10", "run")[0], rev.native("v11", "run")[0]
    )
    for ver in ("v10", "v11"):
        pairs = rev.joins_for(ver, "linked", "export")
        inside = [p for p in pairs if p["a"] in CLIPS and p["b"] in CLIPS]
        for p in pairs:
            p["pass"] = p["mm"] <= 1 and p["deg"] <= 0.5
        assert len(inside) == 13 and all(p["pass"] for p in inside)
        result["connections"][ver] = dict(
            pairs=pairs,
            own=len(inside),
            own_mm=max(p["mm"] for p in inside),
            own_deg=max(p["deg"] for p in inside),
            total_pass=sum(p["pass"] for p in pairs),
        )
        print("LINKED", ver, len(inside), len(pairs), sum(p["pass"] for p in pairs))
    write(base / "trials/linked.json", result)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if len(sys.argv) == 2:
        routes_only(root)
        assemble(root)
    else:
        check(root, *map(Path, sys.argv[2:]))
