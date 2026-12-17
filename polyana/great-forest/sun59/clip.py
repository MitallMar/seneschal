from pathlib import Path
import cv2, json, subprocess
import numpy as np

root = Path(__file__).parent.resolve()
runs = [root / "MovieRef", root / "MovieArc"]


def check_frames():
    data = []
    for d in runs:
        poses = json.loads((d / "04.json").read_text())[66:162]
        assert len(poses) == 96
        assert len(list(d.glob("move*.png"))) == 96
        series = []
        for i in range(96):
            im = cv2.imread(str(d / f"move{i:03}.png"), cv2.IMREAD_GRAYSCALE)
            assert im.shape == (1280, 2046) and im.std() > 10
            series.append(cv2.resize(im, (512, 320), interpolation=cv2.INTER_AREA))
        motion = np.abs(np.diff(np.array(series, dtype=np.int16), axis=0)).mean((1, 2))
        assert motion.min() > 0
        data.append(
            (
                np.array([row[2] + [row[4]] for row in poses]),
                np.array(series, dtype=np.int16),
            )
        )
    assert np.max(np.abs(data[0][0] - data[1][0])) < 0.0001
    dif = np.abs(data[0][1] - data[1][1]).mean((1, 2))
    print("luma MAD, median and max", np.median(dif), np.max(dif))
    assert np.ptp(data[0][0][:, 4]) > 13


def encode():
    name = root / "Compare.mp4"
    args = ["ffmpeg", "-v", "error", "-n"]
    for folder in runs:
        args += ["-framerate", "30", "-i", str(folder / "move%03d.png")]
    labels = [
        "Исходный лес    /    1 226 деревьев с тенями",
        "Проба    /    510 деревьев с тенями в первом кольце",
    ]
    graph = "[0:v]scale=960:600[a];[1:v]scale=960:600[b];[a][b]hstack=inputs=2,pad=1920:672:0:72:color=0x131916,"
    for i, label in enumerate(labels):
        graph += f"drawtext=fontfile=segoeuib.ttf:fontsize=27:fontcolor=0xFAF6E9:x={28 + i * 960}:y=15:text='{label}',"
    graph += "scale=out_color_matrix=bt709,format=yuv420p[out]"
    args += [
        "-filter_complex",
        graph,
        "-map",
        "[out]",
        "-frames:v",
        "96",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "14",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-movflags",
        "+faststart",
        str(name),
    ]
    subprocess.run(args, cwd="C:/Windows/Fonts", check=True)
    stats = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-count_frames",
            "-select_streams",
            "v",
            "-show_entries",
            "stream=nb_read_frames,r_frame_rate,width,height",
            "-of",
            "csv=p=0",
            str(name),
        ]
    ).strip()
    print(stats)
    assert stats == b"1920,672,30/1,96"


if __name__ == "__main__":
    check_frames()
    encode()
