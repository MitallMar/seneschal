"""Time a fixed Layer02 workload. Keep outputs outside both Git and the game."""
import argparse
import hashlib
import json
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


STRATA = "3be70f60a25a268cb16abebd7c78173042fa6ff07c2c5bf161d0d87bbd34a3f7"
SEEDS = (3262, 1901, 7)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def frames(path):
    with path.open("rb") as stream:
        if stream.read(4) != b"LYR2":
            raise ValueError(path)
        header = json.loads(stream.read(int.from_bytes(stream.read(4), "little")))
        return {f["epoch"]: f for f in header["frames"]}


def schedule(depth):
    # Deepest tier of the demo counts visits. Assume 12 visits a year for this test.
    return [i * (12 if depth == 10 else 360) for i in range(1, 16)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("release", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, nargs="+", choices=(1, 2, 4, 8), default=[1, 4, 8])
    parser.add_argument("--limit", type=int, default=330)
    parser.add_argument("--long", action="store_true", help="15 annual samples")
    args = parser.parse_args()
    release = args.release.resolve()
    exe = release / "Strata.exe"
    if digest(exe) != STRATA:
        raise ValueError("Wrong Layer02 release")
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    tasks = [(s, d) for s in SEEDS for d in range(1, 11)]
    refs = {f"{s}-{d}.lyr": digest(release / "pack" / f"{s}-{d}.lyr") for s, d in tasks}
    deadline = time.perf_counter() + args.limit
    for index, n in enumerate(args.workers):
        run = out / f"series{index}-{n}"
        run.mkdir()
        for s, d in tasks:
            (run / f"{s}-{d}").mkdir()

        def measure(pair):
            seed, depth = pair
            work = run / f"{seed}-{depth}"
            start = time.perf_counter()
            if start >= deadline:
                raise TimeoutError("Benchmark limit")
            options = ["--year"]
            if args.long and depth >= 3:
                options = ["--ages", ",".join(map(str, schedule(depth)))]
            proc = subprocess.run(
                [str(exe), "--seed", str(seed), "--depth", str(depth), *options, "--out", str(work)],
                cwd=work, capture_output=True, check=True, timeout=deadline-start,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            stop = time.perf_counter()
            record = json.loads(proc.stdout)
            if (record["seed"], record["depth"]) != pair or not record["frames"]:
                raise ValueError(pair)
            return dict(start=start-t0, end=stop-t0, **record)

        with ThreadPoolExecutor(max_workers=n) as pool:
            t0 = time.perf_counter()
            rows = list(pool.map(measure, tasks))
            elapsed = time.perf_counter() - t0
        files = list(run.glob("*/*.lyr"))
        actual = {f.name: digest(f) for f in files}
        if len(files) != len(refs) or set(actual) != set(refs):
            raise ValueError("Incomplete series")
        for path in files:
            depth = int(path.stem.split("-")[1])
            if args.long and depth >= 3:
                data = frames(path)
                archive = frames(release / "pack" / path.name)
                if list(data) != [0, *schedule(depth)]:
                    raise ValueError(f"Bad dates: {path}")
                for epoch in (0, schedule(depth)[0]):
                    if data[epoch] != archive[epoch]:
                        raise ValueError(f"Frame differs: {path}, {epoch}")
            elif actual[path.name] != refs[path.name]:
                raise ValueError(f"File differs: {path}")
        summary = dict(workers=n, seconds=elapsed, files=len(files),
                       frames=sum(len(x["frames"]) for x in rows),
                       bytes=sum(f.stat().st_size for f in files))
        (run / "results.json").write_text(json.dumps(dict(**summary, rows=rows, hashes=actual)), encoding="utf-8")
        print(summary, flush=True)


if __name__ == "__main__":
    main()
