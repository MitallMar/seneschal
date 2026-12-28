"""Isolated Windows replay. Work on verified copies only. Never change the delivered films."""

import argparse
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
ART = Path("C:/Polyana/Dolya/art")
COPY = Path("C:/Polyana/_work/VideoCheck01")
RESULTS = PROJECT / "outputs/video-check"
trial = os.environ.get("SENESCHAL_VIDEO_TRIAL", "")
if trial:
    if not re.fullmatch(r"[a-z0-9-]{1,32}", trial):
        raise ValueError("use a short lowercase trial ID")
    COPY = COPY.with_name(COPY.name + "-" + trial)
    RESULTS = RESULTS.with_name(RESULTS.name + "-" + trial)
RUNS = {
    "family01": ("Borzye01", "Борзые — три формы", ""),
    "mix01": ("HoundMix01", "Гончая В+", ""),
    "turns02": ("HoundTurn01", "Гончая — развороты", "turns"),
    "combo02": ("HoundTurn01", "Гончая — повторная атака", "combo"),
}
BASELINES = {
    "Borzye01": "05fbd19241248961cb8b646a3e55411e7fc577407308b583c7b0092d27a077f5",
    "HoundMix01": "aace0f125aa84b3cf96b7890020e562d2e48d622221702a8187f6ce355fa98bb",
    "HoundTurn01": "c5eb9a062afa35575aec733924c3d3434a9cfd3eca274b4775c0c2029786b301",
}


def frozen(script, lab):
    source = script.read_text(encoding="utf-8-sig")
    need(
        hashlib.sha256(source.encode()).hexdigest() == BASELINES[lab],
        "baseline changed",
    )
    return source


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def write(path, data):
    with path.open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2, allow_nan=False)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def inputs(label):
    lab, title, _ = RUNS[label]
    folder = ART / lab
    src = folder / "50-trials" / label
    shots = read(src / "shots.json")
    paths = [src / "shots.json", *(folder / (title + s + ".mp4") for s in [" 4К", ""])]
    paths.extend(src / "frames" / f"{i:05d}.jpg" for i in range(shots["frames"]))
    for p in paths:
        yield p, p.relative_to(folder)
    yield (
        PROJECT / "polyana/ustye" / lab.lower() / "source/check_video.py",
        Path("source/check_video.py"),
    )


def prepare(label):
    root = COPY / label
    need(
        not root.exists() and not (RESULTS / (label + "-files.json")).exists(),
        "use a new trial ID",
    )
    (root / "review").mkdir(parents=True, exist_ok=False)
    manifest = {}
    for p, relative in inputs(label):
        dest = root / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        need(p.is_file() and p.resolve() == p and not dest.exists(), p.name)
        shutil.copyfile(p, dest)
        sha = digest(dest)
        need(digest(p) == sha, p.name)
        manifest[relative.as_posix()] = sha
    write(RESULTS / (label + "-files.json"), manifest)
    print(label, len(manifest), "verified", flush=True)


def peak(process):
    # PROCESS_MEMORY_COUNTERS. Query before closing the Windows process handle.
    class Counters(ctypes.Structure):
        _fields_ = [
            ("cb", ctypes.c_ulong),
            ("faults", ctypes.c_ulong),
            ("peak", ctypes.c_size_t),
            ("more", ctypes.c_size_t * 7),
        ]

    data = Counters()
    data.cb = ctypes.sizeof(data)
    ok = ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.c_void_p(int(process._handle)), ctypes.byref(data), data.cb
    )
    need(ok, "process memory counters")
    return data.peak


class WholeJob:
    """Peak committed memory of the process tree, including both FFmpeg readers."""

    def __init__(self):
        self.api = ctypes.windll.kernel32
        self.api.CreateJobObjectW.restype = ctypes.c_void_p
        self.handle = ctypes.c_void_p(self.api.CreateJobObjectW(None, None))
        need(
            self.handle.value and ctypes.sizeof(ctypes.c_void_p) == 8, "Windows x64 job"
        )

    def attach(self, proc):
        self.attached = bool(
            self.api.AssignProcessToJobObject(
                self.handle, ctypes.c_void_p(int(proc._handle))
            )
        )

    def finish(self):
        # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, Win64. Last SIZE_T is PeakJobMemoryUsed.
        info = (ctypes.c_uint64 * 18)()
        try:
            if self.attached and self.api.QueryInformationJobObject(
                self.handle, 9, ctypes.byref(info), ctypes.sizeof(info), None
            ):
                return info[-1]
            return None
        finally:
            self.api.CloseHandle(self.handle)


def run(label, version, tag):
    lab, _title, cut = RUNS[label]
    root = COPY / label
    need(
        root.resolve() == root and (RESULTS / (label + "-files.json")).is_file(),
        "prepare first",
    )
    out = RESULTS / f"{label}-{version}-{tag}.json"
    need(not out.exists(), "use a new tag")
    if version == "legacy":
        script = root / "source/check_video.py"
        frozen(script, lab)
        need(
            digest(script)
            == digest(
                PROJECT / "polyana/ustye" / lab.lower() / "source/check_video.py"
            ),
            "baseline changed",
        )
        cmd = [str(script), label, *([cut] if cut else [])]
    else:
        script = HERE / "video.py"
        cmd = [str(script), str(root), label]
    job = WholeJob()
    start = time.perf_counter()
    with subprocess.Popen(
        [sys.executable, "-B", "-X", "utf8", *cmd],
        stdout=subprocess.PIPE,
        encoding="utf-8",
        cwd=root,
        env={**os.environ, "SENESCHAL_LAB_STATS":"off"},
    ) as process:
        job.attach(process)
        try:
            stdout, _ = process.communicate(timeout=480)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            raise
        finally:
            committed = job.finish()
        seconds = time.perf_counter() - start
        rss = peak(process)
        need(process.returncode == 0, stdout[:300])
    report = (
        read(root / "review" / (label + "-decode.json"))
        if version == "legacy"
        else json.loads(stdout)
    )
    old = read(ART / lab / "review" / (label + "-decode.json"))
    same = all(report.get(k) == v for k, v in old.items())
    write(
        out,
        {
            "report": report,
            "seconds": seconds,
            "python_peak": rss,
            "job_peak": committed,
            "script": digest(script),
            "archive_equal": same,
        },
    )
    print(
        label,
        version,
        tag,
        round(seconds, 2),
        round(rss / 2**20, 2),
        "archive_equal",
        same,
        flush=True,
    )
    need(same, "archive mismatch")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=["prepare", "legacy", "shared"])
    cli.add_argument("labels", nargs="+", choices=RUNS)
    cli.add_argument("--tag", default="one", choices=["one", "two"])
    args = cli.parse_args()
    RESULTS.mkdir(parents=True, exist_ok=True)
    need(
        COPY.resolve() == COPY and RESULTS.resolve() == RESULTS,
        "redirected work folder",
    )
    for key in args.labels:
        if args.action == "prepare":
            prepare(key)
        else:
            run(key, args.action, args.tag)
