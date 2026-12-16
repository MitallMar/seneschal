"""Проверка совпадения движущихся камер, сравнение времени GPU и световых скачков."""

from report import *
import subprocess


def motion(tag):
    d = Path(tag)
    indexes = []
    for i, p in enumerate(sorted(d.glob("Profile*.csv"))):
        frames = json.loads((d / f"part{i:02}.json").read_text())
        assert len(frames) == 232 and all(f[2] for f in frames[63:223])
        assert abs(frames[220][7] - frames[65][7]) > 10
        assert len(list(d.glob(f"v{i}_*.png"))) == 60
        with p.open(encoding="utf-8-sig") as src:
            rows = list(csv.DictReader(src))[:90]
        assert len(rows) == 90
        print(
            tag,
            i,
            *[
                round(statistics.median(float(x[k]) for x in rows), 3)
                for k in ("GPUTime", "GPU/ShadowDepths", "FrameTime")
            ],
        )
        indexes.append([f[1:11] for f in frames[63:223]])
    assert len(indexes) == 3
    return indexes


a, b = sys.argv[1:]
assert np.allclose(motion(a), motion(b), rtol=0, atol=0.001)
for i in range(3):
    clips = []
    for tag in (a, b):
        cmd = [
            "ffmpeg",
            "-loglevel",
            "error",
            "-threads",
            "3",
            "-i",
            f"{tag}/v{i}_%03d.png",
            "-vf",
            "scale=384:240:flags=area,format=gray",
            "-f",
            "rawvideo",
            "-",
        ]
        frames = (
            np.frombuffer(subprocess.check_output(cmd), np.uint8)
            .reshape((60, 240, 384))
            .astype(np.float32)
        )
        clips.append(frames)
    for f in clips:
        lm = f.mean(axis=(1, 2))
        print(
            i,
            "mean / peak step / frame delta",
            *[
                round(float(x), 3)
                for x in (
                    lm.mean(),
                    abs(np.diff(lm)).max(),
                    abs(np.diff(f, axis=0)).mean(),
                )
            ],
        )
    print("diff", np.mean(abs(clips[0] - clips[1])))
