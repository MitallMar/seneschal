"""Offline final viewer and a silent H.264 proof movie of actual generated frames."""

import json
from pathlib import Path
import numpy as np
import cv2
import os
import sys
import subprocess
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent.resolve()
cv2.setNumThreads(1)
NAMES = ["forward", "back"]


def read(f):
    return json.loads(f.read_text(encoding="utf-8"))


def visual_control(guide, kind):
    rgb = guide["bgr"].copy()
    edge = guide["edge"].copy()
    if kind == "thick":
        edge = np.stack([cv2.dilate(x, np.ones((2, 2), np.uint8)) for x in edge])
    if kind == "gray":
        edge = np.stack([cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in rgb])
    if kind == "static":
        edge[:] = edge[0]
    if kind in ("free", "keys", "five"):
        edge[:] = 128
    if kind == "sparse":
        edge[1::2] = 128
    out = np.repeat(edge[:, :, :, None], 3, axis=-1)
    if kind in ("keys", "edgekeys", "pin", "five"):
        ids = [0, len(rgb) - 1] if kind == "pin" else [0, len(rgb) // 2, len(rgb) - 1]
        if kind == "five":
            ids = [0, 8, 16, 24, 32]
        out[ids] = rgb[ids]
    return out


def export_frames(root, tag, name, arr):
    assert arr.shape == (33, 288, 832, 3) and arr.dtype == np.uint8
    folder = root / "frames" / tag / name
    folder.mkdir(exist_ok=True, parents=True)
    for i, frame in enumerate(arr):
        dst = folder / f"{i}.png"
        assert cv2.imwrite(str(dst), frame, [cv2.IMWRITE_PNG_COMPRESSION, 2])
        assert np.array_equal(cv2.imread(str(dst)), frame)


def build(root, config):
    series = {}
    movies = {}
    done = set()
    for tag, title, comment in config["trials"]:
        folder = root / "runs" / tag
        stats = read(folder / "metrics.json")
        opts = stats["options"]
        assert opts["cases"] == NAMES and opts.get("stride") == 1
        codec = opts.get("codec", False)
        kind = "input" if codec or tag == "input" else opts["control"]
        angle = opts.get("angle", 0)
        suffix = "30x10" if opts.get("front") else "30" if angle else ""
        origin = "input" + suffix
        guide_kind = kind + suffix
        elapsed = {v["tag"]: v["sec"] for v in stats["events"]}
        elapsed = elapsed["back_saved"] - elapsed["forward_saved"] if tag != "input" else None
        row = dict(title=title, comment=comment, seconds=elapsed, guide=guide_kind, source=origin)
        for name in NAMES:
            row[name] = read(folder / (name + "-score.json"))
            for k in (origin, guide_kind):
                if (k, name) in done:
                    continue
                with np.load(root / ("guide" + suffix) / (name + ".npz")) as z:
                    arr = z["bgr"] if k == origin else visual_control(z, kind)
                    export_frames(root, k, name, arr)
                done.add((k, name))
            with np.load(folder / (name + ".npz")) as z:
                arr = z["bgr"]
                if tag in config["film"]:
                    movies[tag, name] = arr
                if tag != "input":
                    export_frames(root, tag, name, arr)
        series[tag] = row
    data = dict(
        trials=series,
        note=config["note"],
        family=read(root / "family/results.json"),
        fit=read(root / "family/fit.json"),
    )
    blob = json.dumps(data, ensure_ascii=False, allow_nan=False, indent=1)
    (root / "results.json").write_text(blob, encoding="utf-8")
    (root / "index.html").write_text(
        (HERE / "viewer.html").read_text(encoding="utf-8").replace("__DATA__", blob), encoding="utf-8"
    )
    return series, movies


def video(root, config, series, movies):
    font = Path(os.environ["WINDIR"]) / "Fonts"
    regular = ImageFont.truetype(str(font / "segoeui.ttf"), 26)
    bold = ImageFont.truetype(str(font / "seguisb.ttf"), 36)
    small = ImageFont.truetype(str(font / "segoeui.ttf"), 22)
    mono = ImageFont.truetype(str(font / "consola.ttf"), 24)

    def plate(tag, i):
        image = Image.new("RGB", (1760, 900), "#111820")
        g = ImageDraw.Draw(image)
        g.text((40, 26), "ДОЛЯ ИСКАТЕЛЯ     /     MOCAP 03", font=mono, fill="#70e4bd")
        g.text((40, 66), series[tag]["title"], font=bold, fill="#f2f1e9")
        g.text((1490, 70), f"КАДР   {i:02} / 32", font=mono, fill="#b1c0c9")
        for j, name in enumerate(NAMES):
            x = 40 + j * 848
            g.text(
                (x, 133),
                ("Проход A    /    Вперёд" if not j else "Проход B    /    Назад"),
                font=regular,
                fill=("#ffc482" if not j else "#70e4bd"),
            )
            p = root / "frames" / series[tag]["guide"] / name / f"{i}.png"
            image.paste(Image.open(p).convert("RGB"), (x, 184))
            image.paste(Image.fromarray(movies[tag, name][i][:, :, ::-1]), (x, 491))
            g.text(
                (x + 12, 193),
                "Управление",
                font=small,
                fill="#dce6e9",
                stroke_width=2,
                stroke_fill="#111820",
            )
            g.text(
                (x + 12, 500),
                "Результат",
                font=small,
                fill="#dce6e9",
                stroke_width=2,
                stroke_fill="#111820",
            )
        g.rectangle((40, 796, 1719, 800), fill="#3e5466")
        g.rectangle((40, 796, 40 + round(1679 * i / 32), 800), fill="#70e4bd")
        g.text((40, 823), config["film"][tag], font=regular, fill="#eef4ee")
        return np.asarray(image)

    filename = root / "Сравнение.mp4"
    assert not filename.exists()
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1760x900",
        "-r",
        "24",
        "-i",
        "pipe:0",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-threads",
        "5",
        "-crf",
        "15",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-an",
        str(filename),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    targets = []
    for tag in config["film"]:
        for i in range(33):
            img = plate(tag, i)
            thumb = cv2.resize(img, (352, 180), interpolation=cv2.INTER_AREA)
            for _ in range(40 if i == 16 else 14 if i in (0, 32) else 4):
                proc.stdin.write(img.tobytes())
                targets.append(thumb)
    proc.stdin.close()
    assert proc.wait() == 0
    cap = cv2.VideoCapture(str(filename))
    errors = []
    for target in targets:
        ok, frame = cap.read()
        assert ok and frame.shape == (900, 1760, 3)
        thumb = cv2.resize(frame, (352, 180), interpolation=cv2.INTER_AREA)
        errors.append(float(np.abs(thumb[:, :, ::-1].astype(float) - target).mean()))
    assert not cap.read()[0] and max(errors) < 4
    cap.release()
    result = dict(frames=len(errors), seconds=len(errors) / 24, peak_mae=max(errors))
    (root / "video.json").write_text(json.dumps(result))
    print("MOVIE_OK", result)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    cfg = read(HERE / "review.json")
    data, movies = build(root, cfg)
    if "--movie" in sys.argv:
        video(root, cfg, data, movies)
    print("VIEW_OK", len(data))
