"""Frozen comparison plan. Deduplicate exclusively by exact input bytes.
Only film/, sync/, obs/, floor/ and neutral data are read by the reconstruction.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import HERE, digest, np, read, write
import observations as obs
import time
import subprocess
from concurrent.futures import ThreadPoolExecutor

RGB = ("pair", "small", "trio", "budget")
CLASSIC = ("stock", "raw", "rigid", "gap", "filtered", "kin", "lock", "joint")


def methods(m):
    return CLASSIC + (("edge", "plant") if m in RGB else ())


def freeze(base):
    src = (
        "PROTOCOL.md",
        "common02.py",
        "learn.py",
        "readfilm.py",
        "observations.py",
        "capture.py",
        "raster.cpp",
        "motionfit.py",
        "bundle.py",
        "edges.py",
        "series.py",
        "stock02.py",
        "asymmetry.py",
        "synth.py",
        "partition.py",
        "validate.py",
        "extract.py",
        "../mocap01/reconstruct.py",
        "../mocap01/studio.py",
        "../mocap01/stock.py",
    )
    files = {f: digest(HERE / f) for f in src}
    net = read(base / "network/history.json")
    assert net["sha"] == digest(base / "network/reader.pt")
    cut = read(base / "network/cut.json")
    assert cut["sha"] == net["sha"]
    doc = dict(files=files, net=net["sha"], cut=cut["choice"], protocol=read(base / "logs/protocol.json"))
    assert doc["protocol"]["protocol"] == files["PROTOCOL.md"]
    assert doc["protocol"]["keypoints"] == digest(base / "fixture/keypoints.json")
    folder = base / "trials"
    folder.mkdir(exist_ok=True)
    file = folder / "freeze.json"
    if file.exists() and read(file) != doc:
        raise ValueError("A frozen protocol already exists")
    write(file, doc)
    print("LOCKED", digest(file), cut["choice"])


def plan(base, bank):
    folder = base / bank
    if bank == "sealed":
        protocol = read(base / "trials/freeze.json")
        for f, sha in protocol["files"].items():
            if digest(HERE / f) != sha:
                raise ValueError("Frozen source changed: " + f)
        assert protocol["net"] == read(folder / "reader.json")["sha"]
    tags = list(read(folder / "films.json"))
    unique = {}
    canonical = {}
    for tag in tags:
        paths = [folder / k / (tag + f"_{size}.npz") for k in ("film", "sync") for size in (448, 365)]
        paths += [folder / "floor" / (tag + ".npz")]
        paths += [folder / "obs" / m / (tag + ".npz") for m in obs.MODES if m not in ("perfect", "occ")]
        hashes = tuple(digest(p) for p in paths)
        if hashes not in unique:
            unique[hashes] = tag
        canonical[tag] = unique[hashes]
    write(folder / "unique.json", canonical)
    print("UNIQUE", len(unique), "of", len(tags))
    return list(unique.values())


def run(base, bank, group, i=0, n=1):
    folder = base / bank
    tags = list(dict.fromkeys(read(folder / "unique.json").values()))
    if group == "stock":
        import stock02

        stock02.worker(base, bank, obs.MODES, i, n, tags)
        return
    now = time.perf_counter()
    if group == "IK":
        import motionfit, bundle

        for mode in obs.MODES:
            for tag in tags:
                dur = motionfit.compute(base, bank, mode, tag)
                fit = bundle.solve(base, bank, mode, tag)
                print("IK", mode, tag, round(dur, 2), round(fit, 2), flush=True)
    elif group == "RGB":
        import edges

        for m in RGB:
            for tag in tags:
                t = edges.solve(base, bank, m, tag)
                print("RGB", m, tag, np.round(t, 4), flush=True)
    else:
        raise ValueError(group)
    print(group + "_OK", round(time.perf_counter() - now, 2), flush=True)


def submit(base, bank, group, n):
    if group != "stock":
        assert n == 1

    def task(i):
        start = time.perf_counter()
        log = base / "logs" / (bank + "-" + group + str(i) + ".log")
        with log.open("w") as stream:
            result = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    "-X",
                    "utf8",
                    __file__,
                    str(base),
                    bank,
                    "worker",
                    group,
                    str(i),
                    str(n),
                ],
                stdout=stream,
                stderr=subprocess.STDOUT,
            )
        elapsed = time.perf_counter() - start
        write(log.with_suffix(".json"), dict(code=result.returncode, wall=elapsed))
        assert not result.returncode and group.upper() + "_OK" in log.read_text()
        print(group, i, round(elapsed, 2), flush=True)

    with ThreadPoolExecutor(n) as pool:
        list(pool.map(task, range(n)))


if __name__ == "__main__":
    base = Path(sys.argv[1])
    bank = sys.argv[2]
    action = sys.argv[3]
    if action == "plan":
        plan(base, bank)
    elif action == "freeze":
        freeze(base)
    elif action == "worker":
        run(base, bank, sys.argv[4], *map(int, sys.argv[5:7]))
    else:
        submit(base, bank, action, int(sys.argv[4]) if len(sys.argv) > 4 else 1)
