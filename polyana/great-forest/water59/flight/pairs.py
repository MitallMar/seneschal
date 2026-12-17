from pathlib import Path
import cv2, json, sys, subprocess
import numpy as np


def pair(name, left, right, titles):
    args = ["ffmpeg", "-loglevel", "error", "-n"]
    paths = []
    graph = ""
    for i, tag in enumerate([left, right]):
        p = Path(tag)
        meta = json.loads((p / "render.json").read_text())
        assert (p / "done").read_text() == p.name and not (p / "error.txt").exists()
        assert meta["rate"] == [30, 1] and meta["width"] == 1280
        count = meta["count"]
        assert len(list(p.glob("Water.*.png"))) == count
        poses = np.array(
            [json.loads(l) for l in (p / "path.jsonl").read_text().splitlines()]
        )
        if name == "Flight":
            assert meta["cv"] == [2, -1.5, 1] and count == 150
            k = np.where(np.diff(poses[:, 3]) > 0)[0][-1] + 1
            poses = poses[k - 149 : k + 1]
            assert np.all(np.diff(poses[:, 3]) > 0)
        else:
            assert np.ptp(poses[:, 1:], axis=0).max() < 1e-4
        paths.append(poses)
        args += ["-framerate", "30", "-i", str(p / "Water.%04d.png")]
        graph += f"[{i}:v]scale=960:540:flags=lanczos,pad=960:602:0:62:color=0x141812,drawtext=fontfile='C\\:/Windows/Fonts/segoeui.ttf':text='{titles[i]}':fontsize=27:fontcolor=0xf5ebd7:x=28:y=17[s{i}];"
    if name == "Flight":
        assert np.allclose(*paths, atol=1e-5, rtol=0)
    else:
        assert np.allclose(paths[0][0, 1:], paths[1][0, 1:])
    out = name + ".mp4"
    subprocess.run(
        args
        + [
            "-filter_complex",
            graph + "[s0][s1]hstack=inputs=2:shortest=1",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "14",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            out,
        ],
        check=True,
    )
    cap = cv2.VideoCapture(out)
    assert cap.get(cv2.CAP_PROP_FPS) == 30
    n = 0
    while cap.read()[0]:
        n += 1
    assert n == count
    print(name, n)


if __name__ == "__main__":
    pair(*sys.argv[1:4], sys.argv[4:])
