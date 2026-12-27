"""Counterfactuals on the two synthetic development motions, without retraining.
H.264 is a local round trip through a pipe. No intermediate videos are stored.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import np, arrayfile, read, write, quant, norm, save, Stage
from readfilm import read_batch, load, sync
from observations import choose
from motionfit import construct, rays
from bundle import bundle
from edges import refine, SCHEDULE
from quality import score
from time import perf_counter
import subprocess
import cv2


def codec(images, crf):
    n, v, h, w, ch = images.shape
    # All panels share one encoded strip at the same per-view resolution.
    frame = images.transpose(0, 2, 1, 3, 4).reshape(n, h, w * v, ch)
    ff = ["ffmpeg", "-v", "error", "-nostdin", "-threads", "2", "-filter_threads", "1"]

    def pipe(args, raw):
        return subprocess.run(ff + args, input=raw, stdout=subprocess.PIPE, check=True).stdout

    bitstream = pipe(
        [
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "-s",
            f"{w * v}x{h}",
            "-r",
            "60",
            "-i",
            "pipe:0",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-preset",
            "fast",
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-f",
            "h264",
            "pipe:1",
        ],
        frame.tobytes(),
    )
    raw = pipe(["-f", "h264", "-i", "pipe:0", "-pix_fmt", "bgr24", "-f", "rawvideo", "pipe:1"], bitstream)
    return np.frombuffer(raw, np.uint8).reshape(n, h, v, w, ch).transpose(0, 2, 1, 3, 4).copy()


def alter(x, mode):
    if mode.startswith("crf"):
        return codec(x, int(mode[3:]))
    if mode == "mono":
        grey = (x @ [0.114, 0.587, 0.299]).astype(np.uint8)
        return grey[..., None].repeat(3, -1)
    if mode == "warm":
        return np.clip(x * [0.84, 0.96, 1.1] + [4, 0, 6], 0, 255).astype(np.uint8)
    if mode == "blur":
        return np.stack([[cv2.GaussianBlur(row, (7, 7), 1.45) for row in item] for item in x])
    return x.copy()


def bench(root, stage, net, model, sha, tag, mode, cut):
    d = arrayfile(root / "dev/film" / (tag + "_448.npz"))
    target = arrayfile(root / "vault/dev" / (tag + "_448.npz"))
    ground = arrayfile(root / "vault/dev" / (tag + ".npz"))
    images = alter(d["bgr"][:, :2], mode)
    start = perf_counter()
    if mode in ("shift", "retime"):
        raw = arrayfile(root / "stress" / tag / "clean.npz")
        for key in ("uv", "conf", "shutter"):
            raw[key][:-1, 1] = raw[key][1:, 1]
        images[:-1, 1] = images[1:, 1]
        if mode == "retime":
            raw["shutter"][-1, 1] += 1.0 / 60
        else:
            raw["shutter"][:, 1] = d["shutter"][:, 1]
    else:
        u, c = read_batch(net, model, images, True)
        raw = dict(uv=u, conf=c, shutter=d["shutter"][:, :2])
    if mode == "clean":
        save(root / "stress" / tag / "clean.npz", **raw)
    aligned = sync(raw, d["shutter"][:, 0])
    obs = choose(
        stage.rig,
        dict(**aligned, A=d["A"][:2], b=d["b"][:2], views=d["views"][:2], size=448, reader=sha),
        "pair",
        cut,
    )
    duration = perf_counter() - start
    e = norm(aligned["uv"][:, :, :56] - target["uv"][:, :2])
    a = norm(aligned["uv"][:, :, 56:] - target["uv"][:, :2])
    stats = score(e, a, target["visible"][:, :2], obs["seen"])
    X = rays(stage.rig, obs, "filtered")
    G, P = construct(stage.rig, X, True)
    G, P = bundle(stage.rig, obs, G, P)
    coords = norm(P[:, 1:] - ground["P"][:, 1:]) * 1000
    stats["centres"] = quant(coords)
    stats["seconds"] = duration
    stats["missing_frames"] = int((~aligned["valid"]).sum())
    if mode in ("clean", "crf23", "warm", "blur") and tag == "c00":
        # Separate, short surface stress case. Keep the same schedule and weights.
        _, P, log = refine(stage, G, P, obs, images, SCHEDULE, workers=1)
        stats["edge"] = quant(norm(P[:, 1:] - ground["P"][:, 1:]) * 1000)
        stats["edge_error"] = log[-1]["px"]
    return stats


if __name__ == "__main__":
    root = Path(sys.argv[1])
    stage = Stage(root)
    net, model, sha = load(root)
    cut = read(root / "network/cut.json")["choice"]["cut"]
    results = {}
    for mode in ("clean", "shift", "retime", "crf23", "crf35", "warm", "blur", "mono"):
        for tag in ("c00", "c01"):
            stats = bench(root, stage, net, model, sha, tag, mode, cut)
            results[tag + "/" + mode] = stats
            write(root / "trials/stress.json", dict(reader=sha, cut=cut, results=results))
            print(
                tag,
                mode,
                round(stats["pck8"], 3),
                round(stats["centres"][1], 2),
                stats.get("edge", []),
                flush=True,
            )
    print("STRESS_OK", len(results))
