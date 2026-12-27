"""Join the captured 60 fps passes. Verify decoded order, frame count and picture error."""

from pathlib import Path
import json, sys, subprocess
import numpy as np
from PIL import Image

folder = Path(sys.argv[1])
output = Path(sys.argv[2])
phases = json.loads((folder / "phases.json").read_text())
assert len(phases) == 306 and len(set(k[0] for k in phases)) == 306 and not output.exists()
for target, expected in [(7, 12.08), (72, 12.0), (96, 12.0)]:
    assert abs(phases[34 + target][-1] - expected) < 0.05
passes = [("real", 34, 5), ("slow", 136, 2), ("bones", 136, 2), ("real", 34, 4)]
frames = []
cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-n"]
for tag, n, loops in passes:
    cmd.extend(
        ["-stream_loop", str(loops - 1), "-framerate", "60", "-i", str(folder / (tag + "-%03d.png"))]
    )
    frames += [tag + "-%03d.png" % i for i in range(n)] * loops
cmd += [
    "-filter_complex",
    "[0:v][1:v][2:v][3:v]concat=n=4:v=1:a=0,format=yuv420p[out]",
    "-map",
    "[out]",
    "-c:v",
    "libx264",
    "-preset",
    "veryfast",
    "-threads",
    "6",
    "-crf",
    "15",
    "-movflags",
    "+faststart",
    str(output),
]
subprocess.run(cmd, check=True)
d = json.loads(
    subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(output)])
)["streams"][0]
assert (
    int(d["nb_frames"]) == len(frames)
    and d["avg_frame_rate"] == "60/1"
    and [d["width"], d["height"]] == [1920, 1080]
)
cmd = [
    "ffmpeg",
    "-v",
    "error",
    "-i",
    str(output),
    "-vf",
    "scale=480:270:flags=area",
    "-f",
    "rawvideo",
    "-pix_fmt",
    "rgb24",
    "-",
]
images = {}
diff = []
with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
    for label in frames:
        if label not in images:
            with Image.open(folder / label) as image:
                images[label] = np.asarray(
                    image.convert("RGB").resize((480, 270), Image.Resampling.BOX), np.int16
                )
        actual = np.frombuffer(proc.stdout.read(480 * 270 * 3), np.uint8).reshape(270, 480, 3)
        diff.append(float(abs(actual - images[label]).mean()))
    assert not proc.stdout.read(1) and proc.wait() == 0
report = dict(
    count=len(diff), max_error=max(diff), mean_error=float(np.mean(diff)), unique=len(images), passes=passes
)
assert report["unique"] == 306 and report["max_error"] < 4
(folder / "encoded.json").write_text(json.dumps(report, indent=2))
print("PASS MP4", report)
