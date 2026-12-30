"""Reproduce the Windows cache issue, compare fresh outputs and time process launches.

Use "python -I -B -X utf8 rerun.py --run <fresh-directory>" from the lab after
loading env.ps1. The input directories must contain the untouched entrant files
and blood/verify from the pinned upstream tag. No writes in those directories.
"""
from pathlib import Path
from statistics import median
import argparse
from hashlib import sha256
import json
import os
import platform
import shutil
import subprocess
import sys
import time

LAB = Path(__file__).resolve().parent


def need(test, *msg):
    if not test:
        raise RuntimeError(msg)


def norm(data):
    return data.replace(b"\r\n", b"\n").removeprefix(b"\xef\xbb\xbf")


def files(root):
    return {f.relative_to(root).as_posix(): sha256(f.read_bytes()).hexdigest()
            for f in root.rglob("*") if f.is_file()}


def inputs(source):
    return {name: sha256((source/name).read_bytes()).hexdigest() for name in
            ["workspace.blood", "app/main.blood", "app/package.blood"]} | {
                "verify/"+k: v for k,v in files(source/"verify").items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True, help="new directory, outside the two entrants")
    opts = parser.parse_args()
    base = opts.run.resolve()
    need(not base.exists(), "please choose a fresh run directory")
    base.mkdir(parents=True)
    root = base/"checkout"
    root.mkdir()
    temp = base/"tmp"
    temp.mkdir()
    source = LAB/"blood"
    staged = inputs(source)
    need(len(staged) == 44, "incomplete dependency", len(staged))
    for k in staged:
        (root/k).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(source/k, root/k)
    need(staged == files(root), "staging changed a file")
    runs = dict(inputs=len(staged), python=platform.python_version(), system=platform.system(),
                arch=platform.machine(), results={}, continuous=[])
    cache_good = base/"outer-cache"
    cache_bad = root/"cache"
    for folder in (cache_good, cache_bad):
        folder.mkdir()
    env = dict(os.environ, TEMP=str(temp), TMP=str(temp), BLOOD_NO_VERDICT_CACHE="1",
               BLOOD_CACHE_DIR=str(cache_good))
    exe = shutil.which("blood")
    need(exe, "blood not on PATH")
    bcmd = [exe, "run", "app.main"]
    pcmd = [sys.executable, "-I", "-B", "-X", "utf8", str(LAB/"python"/"verify.py")]
    gold = {s:norm((LAB/s/"output.txt").read_bytes()) for s in ("python", "blood")}
    for tag, buf in gold.items():
        edges = [x for x in buf.splitlines() if x.startswith(b"EDGE ")]
        need(len(edges) == len(set(edges)) == 80 and buf.endswith(b"PASS\n"), tag, "bad fixture")
    need(sorted(x for x in gold["python"].splitlines() if x.startswith(b"EDGE ")) ==
         sorted(x for x in gold["blood"].splitlines() if x.startswith(b"EDGE ")), "different entrant graphs")

    def one(command, *, verify=None, name=None, cache=cache_good, bad=False):
        child_env = dict(env, BLOOD_CACHE_DIR=str(cache))
        start = time.perf_counter_ns()
        p = subprocess.run(command, cwd=root, env=child_env, capture_output=True, timeout=180)
        ms = (time.perf_counter_ns()-start)/1e6
        if bad:
            need(p.returncode == 2 and b"inside checkout" in p.stderr and not p.stdout,
                 "expected cache placement diagnostic", p.returncode, p.stderr[:400])
        else:
            need(p.returncode == 0 and not p.stderr.strip(), name, p.returncode, p.stderr[:600])
            if verify:
                need(norm(p.stdout) == gold[verify], name, "output differs", len(p.stdout))
        if name:
            (base/(name+".out")).write_bytes(p.stdout)
            (base/(name+".err")).write_bytes(p.stderr)
            runs["results"][name] = dict(exit=p.returncode, elapsed_ms=ms,
                    stdout_bytes=len(p.stdout),stderr_bytes=len(p.stderr),
                    normalized_sha256=sha256(norm(p.stdout)).hexdigest())
            print(name, p.returncode, f"{ms:.3f} ms", flush=True)
        return ms

    one([exe, "--version"], name="version")
    need(b"blood 0.0.28 " in (base/"version.out").read_bytes(), "compiler version")
    need(not list(cache_good.iterdir()), "prewarmed cache")
    one(bcmd, name="nested1", cache=cache_bad, bad=True)
    one(bcmd, name="outside1", verify="blood")
    one(bcmd, name="nested2", cache=cache_bad, bad=True)
    one(bcmd, name="outside2", verify="blood")
    for n in (1, 2):
        tag = f"tests{n}"
        one([exe, "test", "app"], name=tag)
        report = (base/(tag+".out")).read_bytes()
        need(b"executed=2 passed=2 failed=0 skipped=0 refused=0" in report, "test verdict", report)
    one([exe, "lint", "app"], name="lint")
    one(pcmd, name="python", verify="python")
    release = base/("relay.exe" if os.name == "nt" else "relay")
    new_cache = base/"release-cache"
    need(not new_cache.exists(), "release cache not empty")
    one([exe, "build", "app.main", "--release", "-o", str(release)], name="release-build", cache=new_cache)
    need(release.is_file(), "no executable")
    runs["release_bytes"] = release.stat().st_size
    commands = {"python": pcmd, "blood": [str(release)]}
    # Two warmups each, then exactly twelve pairs in alternating order.
    warm, pairs = [], []
    for k in range(14):
        order = ["python", "blood"] if k % 2 == 0 else ["blood", "python"]
        row = dict(order=order)
        for tag in order:
            row[tag] = one(commands[tag], verify=tag)
        (warm if k < 2 else pairs).append(row)
    runs.update(warm=warm, pairs=pairs)
    # Secondary question: repeated CLI invocation including compiler work.
    for _ in range(2):
        one(bcmd, verify="blood")
    runs["continuous"] = [one(bcmd, verify="blood") for _ in range(12)]
    for tag, sample in [("python",[p["python"] for p in pairs]),
                        ("blood",[p["blood"] for p in pairs]), ("blood_run",runs["continuous"])]:
        summary = dict(n=len(sample), min_ms=min(sample), median_ms=median(sample), max_ms=max(sample))
        runs[tag+"_timing"] = summary
        print(tag, summary)
    need(staged == inputs(root) == inputs(source), "inputs changed")
    (base/"timings.json").write_text(json.dumps(runs, indent=2)+"\n", encoding="utf-8", newline="\n")
    print("PASS")


if __name__ == "__main__":
    main()
