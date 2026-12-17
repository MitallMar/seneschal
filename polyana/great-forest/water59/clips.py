from pathlib import Path
import cv2, json, subprocess, sys
import numpy as np

root = Path(__file__).parent.resolve()


def series(t):
    folder = root / t
    meta = json.loads((folder / "render.json").read_text())
    assert meta["rate"] == [30, 1] and meta["cv"] == [1, -1, 1]
    assert (folder / "done").read_text() == t and not (folder / "error.txt").exists()
    assert meta["width"] == 1280 and meta["samples"] == 1
    return np.array(
        [json.loads(r) for r in (folder / "path.jsonl").read_text().splitlines()]
    )


def verify(t):
    poses = series(t)
    files = sorted((root / t).glob("Water.*.png"))
    assert len(files) == json.loads((root / t / "render.json").read_text())["count"]
    assert np.max(np.ptp(poses[-len(files) :, 1:], axis=0)) < 0.001
    delta = []
    light = []
    prev = None
    for i, f in enumerate(files):
        assert f.name == f"Water.{i:04d}.png"
        img = cv2.imread(str(f), 0)
        assert img.shape == (720, 1280) and img.std() > 8
        if prev is not None:
            delta.append(cv2.absdiff(img, prev).mean())
        light.append(img.mean())
        prev = img
    print(
        t,
        len(files),
        "luma",
        np.percentile(light, [0, 50, 100]).round(2),
        "frame delta",
        np.percentile(delta, [0, 50, 100]).round(3),
    )
    assert min(delta) > 0


def render(name, shots, graph, count):
    out = root / (name + ".mp4")
    args = ["ffmpeg", "-hide_banner", "-v", "error", "-n"]
    for t in shots:
        verify(t)
        args += ["-framerate", "30", "-i", str(root / t / "Water.%04d.png")]
    subprocess.run(
        args
        + [
            "-filter_complex",
            graph,
            "-map",
            "[v]",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out),
        ],
        check=True,
    )
    cap = cv2.VideoCapture(str(out))
    assert cap.get(cv2.CAP_PROP_FPS) == 30
    n = 0
    while cap.read()[0]:
        n += 1
    assert n == count
    print(out, n)


if __name__ == "__main__":
    if "base" in sys.argv:
        render(
            "Swamp",
            ["Bank", "Low", "Close"],
            "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
            420,
        )
    if "pair" in sys.argv:
        shots = ["Bank", "OliveShape"]
        assert np.allclose(series(shots[0]), series(shots[1]), atol=1.0e-5, rtol=0.0)
        titles = ["Исходная ряска", "Проба   /   оттенок и контур"]
        graph = "".join(
            f"[{i}:v]scale=960:540:flags=lanczos,pad=960:602:0:62:color=0x141812,drawtext=fontfile='C\\:/Windows/Fonts/segoeui.ttf':text='{title}':fontsize=27:fontcolor=0xf5ebd7:x=28:y=17[s{i}];"
            for i, title in enumerate(titles)
        )
        render("Compare", shots, graph + "[s0][s1]hstack=inputs=2[v]", 120)
