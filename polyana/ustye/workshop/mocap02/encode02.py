"""Encode local Godot captures. Check the decoded frame at every timeline position."""

import sys
import json
from pathlib import Path
import cv2
import subprocess
import numpy as np
from hashlib import sha256


def encode(folder, out):
    info = json.loads((folder / "edit.json").read_text())
    order = info["order"]
    assert set(order) == set(info["proof"]) == set(p.name for p in folder.glob("*.png"))
    assert not out.exists() and len(info["proof"]) == 567
    cv2.setNumThreads(1)
    proc = subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-n",
            "-f",
            "image2pipe",
            "-framerate",
            "60",
            "-c:v",
            "png",
            "-i",
            "pipe:0",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-threads",
            "6",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out),
        ],
        stdin=subprocess.PIPE,
    )
    targets = {}
    hashes = {}
    for name in order:
        data = (folder / name).read_bytes()
        if name not in targets:
            pix = cv2.imdecode(np.frombuffer(data, np.uint8), 1)
            assert pix.shape == (1080, 1920, 3) and np.std(pix) > 20
            targets[name] = cv2.resize(pix, (320, 180), interpolation=cv2.INTER_AREA)
            hashes[name] = sha256(data).hexdigest()
        proc.stdin.write(data)
    proc.stdin.close()
    assert proc.wait() == 0
    probe = json.loads(
        subprocess.check_output(["ffprobe", "-v", "error", "-of", "json", "-show_streams", str(out)])
    )
    assert len(probe["streams"]) == 1
    stream = probe["streams"][0]
    assert (
        stream["codec_name"] == "h264"
        and stream["avg_frame_rate"] == "60/1"
        and int(stream["nb_frames"]) == len(order)
    )
    cap = cv2.VideoCapture(str(out))
    errors = []
    for name in order:
        ok, frame = cap.read()
        assert ok and frame.shape == (1080, 1920, 3)
        thumb = cv2.resize(frame, (320, 180), interpolation=cv2.INTER_AREA)
        errors.append(float(np.abs(thumb.astype(float) - targets[name]).mean()))
    assert not cap.read()[0]
    cap.release()
    score = dict(
        decoded=len(errors),
        seconds=len(errors) / 60,
        unique=len(targets),
        hashes=hashes,
        mae=np.percentile(errors, [50, 95, 100]).tolist(),
        video_sha=sha256(out.read_bytes()).hexdigest(),
    )
    (folder / "decoded.json").write_text(json.dumps(score))
    print("DECODED", score["decoded"], score["mae"], score["video_sha"])
    assert max(errors) < 4


if __name__ == "__main__":
    encode(Path(sys.argv[1]), Path(sys.argv[2]))
