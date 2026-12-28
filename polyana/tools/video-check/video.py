"""Read-only paired 4K/1080p comparison for Workshop cut sheets."""

import argparse
import json
import subprocess
import sys
from contextlib import ExitStack, contextmanager
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image

# Name, horizontal and vertical starts, width and height in 256 x 144.
PROFILES = {
    "family01": ("Борзые — три формы", (2, 87, 172), (11, 74), 82, 62),
    "mix01": ("Гончая В+", (2, 87, 172), (16, 89), 82, 46),
    "turns02": ("Гончая — развороты", (2, 130), (16,), 124, 117),
    "combo02": ("Гончая — повторная атака", (2, 130), (16,), 124, 117),
}
SIZE = 256 * 144 * 3
MARGIN = 0.1


class Failure(ValueError):
    def __init__(self, reason, index=None, width=None):
        self.reason, self.index, self.width = reason, index, width
        super().__init__(f"{reason} | frame={index} width={width}")


def regions(label):
    _, xs, ys, w, h = PROFILES[label]
    if (
        not xs
        or not ys
        or any(
            not (0 <= x < x + w <= 256 and 0 <= y < y + h <= 144)
            for x in xs
            for y in ys
        )
    ):
        raise Failure("invalid panel layout")
    return [(slice(y, y + h), slice(x, x + w)) for x in xs for y in ys]


def inputs(root, label):
    folder = root / "50-trials" / label
    shots = json.loads((folder / "shots.json").read_text(encoding="utf-8-sig"))
    pos = 0
    for shot in shots["shots"]:
        _, start, count, *_ = shot
        if (
            type(start) is not int
            or start != pos
            or type(count) is not int
            or count <= 0
        ):
            raise Failure("non-contiguous shots", pos)
        pos += count
    frames = sorted((folder / "frames").iterdir())
    if (
        shots["errors"]
        or shots["proof"] is not False
        or type(shots["frames"]) is not int
        or not pos
        or len(frames) != shots["frames"]
        or len(frames) != pos
    ):
        raise Failure("invalid capture or frame count")
    for i, f in enumerate(frames):
        if f.name != f"{i:05d}.jpg" or not f.is_file() or f.is_symlink():
            raise Failure("invalid frame path", i)
    return frames


def source(f):
    with Image.open(f) as im:
        if im.size != (3840, 2160) or im.format != "JPEG":
            raise Failure("invalid source " + f.name)
    a = cv.imdecode(np.fromfile(f, np.uint8), cv.IMREAD_REDUCED_COLOR_4)
    if a is None or a.shape != (540, 960, 3):
        raise Failure("cannot decode " + f.name)
    return cv.resize(a, (256, 144), interpolation=cv.INTER_AREA)


def probe(file, width, count):
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v",
                "-show_entries",
                "stream=codec_name,width,height,avg_frame_rate,nb_frames",
                "-of",
                "json",
                str(file),
            ]
        )
    )
    streams = info["streams"]
    if len(streams) != 1:
        raise Failure("expected one video stream", width=width)
    v = streams[0]
    if (
        v["codec_name"],
        v["width"],
        v["height"],
        v["avg_frame_rate"],
        int(v["nb_frames"]),
    ) != ("h264", width, width * 9 // 16, "60/1", count):
        raise Failure("wrong format, rate or length", width=width)


@contextmanager
def decode(file):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-v",
        "error",
        "-xerror",
        "-threads",
        "3",
        "-i",
        str(file),
        "-filter_threads",
        "2",
        "-vf",
        "scale=256:144:flags=area:in_color_matrix=bt709,format=bgr24",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:

        def images():
            while raw := proc.stdout.read(SIZE):
                if len(raw) != SIZE:
                    raise Failure("truncated raw frame")
                yield np.frombuffer(raw, "uint8").reshape((144, 256, 3))
            if proc.wait() != 0:
                raise Failure("decoder failed")

        try:
            yield images()
        finally:
            if proc.poll() is None:
                proc.kill()


class Check:
    def __init__(self, width, panels, stream):
        self.width = width
        self.panels = panels
        self.stream = stream
        self.errors = []
        self.worst = (-1, -1)
        self.low = (float("inf"), -1)
        self.previous = None

    def step(self, ref):
        i = len(self.errors)
        z = next(self.stream, None)
        if z is None:
            raise Failure("early end", i, self.width)
        delta = cv.absdiff(z, ref)
        mae = float(delta.mean())
        worst = max(float(delta[p].mean()) for p in self.panels)
        low = min(float(z[p].std()) for p in self.panels)
        if mae >= 5 or worst >= 7 or low <= 3:
            raise Failure(
                f"threshold mae={mae:.3f} panel={worst:.3f} std={low:.3f}",
                i,
                self.width,
            )
        if self.previous is not None:
            prev, old = self.previous
            # Only flag a swap if both directions prefer the other frame.
            if cv.norm(z, prev, cv.NORM_L1) / SIZE + MARGIN < mae and (
                cv.norm(old, ref, cv.NORM_L1) / SIZE + MARGIN < self.errors[-1]
            ):
                raise Failure("adjacent swap", i - 1, self.width)
            # Small motions may have little impact on whole-frame error.
            # For an identical decoded pair also compare its fit to each reference.
            if np.array_equal(old, z) and (
                cv.norm(ref, prev, cv.NORM_L1) / SIZE > 1
                or mae > self.errors[-1] + MARGIN
            ):
                raise Failure("repeated frame with changing source", i, self.width)
        self.previous = ref, z
        self.worst = max(self.worst, (worst, i))
        self.low = min(self.low, (low, i))
        self.errors.append(mae)

    def finish(self):
        if next(self.stream, None) is not None:
            raise Failure("extra frame", len(self.errors), self.width)
        if not self.errors:
            raise Failure("empty video", width=self.width)
        return {
            "width": self.width,
            "frames": len(self.errors),
            "mean": float(np.mean(self.errors)),
            "worst": int(np.argmax(self.errors)),
            "peak": max(self.errors),
            "worst_panel": self.worst,
            "min_panel_std": self.low,
        }


def compare(root, label):
    frames = inputs(root, label)
    result = {"files": len(frames), "bytes": sum(p.stat().st_size for p in frames)}
    checks = []
    with ExitStack() as stack:
        for width, suffix in [(3840, " 4К"), (1920, "")]:
            file = root / (PROFILES[label][0] + suffix + ".mp4")
            probe(file, width, len(frames))
            stream = stack.enter_context(decode(file))
            checks.append(Check(width, regions(label), stream))
        for path in frames:
            ref = source(path)
            for check in checks:
                check.step(ref)
        for check in checks:
            result[str(check.width)] = check.finish()
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("label", choices=PROFILES)
    args = cli.parse_args()
    cv.setNumThreads(2)
    try:
        import runpy

        _log = runpy.run_path(
            Path(__file__).resolve().parents[1] / "lab-stats/stats.py"
        )["start"]("video")
    except Exception:  # noqa: BLE001 - optional local observer

        def _log(*args):
            pass

        print("lab-stats: журнал недоступен", file=sys.stderr)
    try:
        result = compare(args.root, args.label)
        print(json.dumps(result, allow_nan=False))
        _log(args.label, result, False)
    except (
        ValueError,
        TypeError,
        KeyError,
        OSError,
        subprocess.SubprocessError,
        cv.error,
    ) as error:
        _log(
            args.label,
            None,
            (error.width, error.index, error.reason)
            if isinstance(error, Failure)
            else None,
        )
        sys.exit(f"FAIL {error}")
