"""Post-lock transfer through real 4:2:0 files, using the same two synthetic runs.
No tuning or training on the recordings. The decoder sees only an H.264 strip.
"""

import sys
import subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import np, Stage, read, write, digest, norm, quant, cameras, VIEWS, save, arrayfile
from readfilm import read_batch, load
from motionfit import construct, rays
from bundle import bundle
from observations import choose
from edges import refine, SCHEDULE
from pack import tracks
from time import perf_counter


def transcode(base, tag, crf):
    rgb = arrayfile(base / "sealed/film" / (tag + "_448.npz"))["bgr"]
    n = len(rgb)
    assert rgb.shape == (n, 3, 448, 448, 3)
    strip = rgb.transpose(0, 2, 1, 3, 4).reshape(n, 448, 1344, 3)
    file = base / "encoded" / f"{tag}-crf{crf}.mp4"
    if file.exists():
        raise FileExistsError(file)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-n",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "-s",
            "1344x448",
            "-r",
            "60",
            "-i",
            "pipe:0",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-preset",
            "fast",
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-an",
            str(file),
        ],
        input=strip.tobytes(),
        check=True,
    )
    return file


def read_video(file):
    import json

    stream = json.loads(
        subprocess.check_output(["ffprobe", "-v", "error", "-of", "json", "-show_streams", str(file)])
    )["streams"][0]
    assert (
        stream["codec_name"] == "h264"
        and stream["avg_frame_rate"] == "60/1"
        and stream["pix_fmt"] == "yuv420p"
    )
    assert stream["width"] == 1344 and stream["height"] == 448
    buf = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-threads",
            "2",
            "-i",
            str(file),
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "pipe:1",
        ]
    )
    return (
        np.frombuffer(buf, np.uint8)
        .reshape(int(stream["nb_frames"]), 448, 3, 448, 3)
        .transpose(0, 2, 1, 3, 4)
        .copy()
    )


def recover(base, tag, crf, net, model, sha, stage, cut):
    path = base / "encoded" / f"{tag}-crf{crf}.mp4"
    bgr = read_video(path)
    t = perf_counter()
    A, b, _ = cameras(448)
    u, c = read_batch(net, model, bgr, True)
    obs = choose(
        stage.rig,
        dict(
            uv=u,
            conf=c,
            valid=np.ones(c.shape[:2], bool),
            A=A,
            b=b,
            views=np.array(VIEWS),
            seconds=np.arange(len(bgr)) / 60,
            reader=sha,
            size=448,
        ),
        "trio",
        cut,
    )
    X = rays(stage.rig, obs, "filtered")
    G, P = construct(stage.rig, X, True)
    G, P = bundle(stage.rig, obs, G, P)
    G, P, _ = refine(stage, G, P, obs, bgr, SCHEDULE)
    elapsed = perf_counter() - t
    save(path.with_suffix(".npz"), G=G, P=P, uv=u, conf=c, seen=obs["seen"], sha=digest(path))
    buf = tracks(stage.rig, G, P)
    with path.with_suffix(".bin").open("xb") as file:
        file.write(buf.tobytes())
    print(path.name, path.stat().st_size, round(elapsed, 2), flush=True)


def score(base, dump):
    from evaluate import angle, apply
    from asymmetry import decision
    from common02 import C
    from quality import score as vision

    folder = base / "encoded"
    result = {}
    mapping = read(base / "vault/sealed/map.json")
    head = read(dump / "encoded.json")
    skin = np.fromfile(dump / "encoded.bin", "<f4").reshape(-1, 32, 4, 3)
    rig = Stage(base).rig
    ids = [head["names"].index(n) for n in rig.names]
    original = [arrayfile(base / f"measure/{v}/run/ref.npz") for v in ("v10", "v11")]
    for crf in (23, 35):
        rows = {}
        seq = []
        for ver in ("v10", "v11"):
            tag = next(t for t, x in mapping.items() if x == ver + "/run")
            code = tag + "-crf" + str(crf)
            a, n = head["clips"][code]
            M = skin[a : a + n]
            assert n == 137
            d = arrayfile(folder / (code + ".npz"))
            f = folder / (code + ".mp4")
            assert str(d["sha"]) == digest(f)
            gt = arrayfile(base / f"vault/sealed/{tag}_448.npz")
            raw = vision(
                norm(d["uv"][:, :, :56] - gt["uv"]),
                norm(d["uv"][:, :, 56:] - gt["uv"]),
                gt["visible"],
                d["seen"],
            )
            p = apply(M, ids, rig.P @ C.T)
            target = read(base / "trials/coverage.json")
            native = base / "logs" / target["game"]
            h = read(native / "skin.json")
            off, count = h["clips"][ver + "/native/run/ref"]
            assert h["names"] == head["names"] and count == n
            truth = np.memmap(native / "skin.bin", dtype="<f4", mode="r").reshape(-1, 32, 4, 3)[
                off : off + n
            ]
            centres = norm((p - apply(truth, ids, rig.P @ C.T))[:, 1:]) * 1000
            book = read(base / ver / "motion.json")["clips"]["run"]
            T = np.array(book["root"])[:, 1:3]
            key_mm = (
                1000
                * norm(
                    p[::4, 1:]
                    - (d["P"][:, 1:] @ C.T + np.column_stack([T[:, 0], T[:, 0] * 0, T[:, 1]])[:, None])
                ).max()
            )
            assert key_mm < 0.05
            arms = p[:, [[11, 12, 13, 14], [16, 17, 18, 19]]]
            joints = np.diff(arms, axis=2)
            v = joints / norm(joints)[..., None]
            bends = np.degrees(np.arccos(np.clip((v[:, :, 1] * v[:, :, 2]).sum(-1), -1, 1)))
            reach = norm(arms[:, :, 3] - arms[:, :, 0]) * 1000
            seq.append(dict(wrist=bends, reach=reach))
            rows[ver] = dict(
                vision=raw,
                centres=quant(centres),
                key_mm=float(key_mm),
                bytes=f.stat().st_size,
                angular=quant(angle(M[:, ids[1:], :3], truth[:, ids[1:], :3])),
            )
        result[str(crf)] = dict(comparison=decision(*seq, *original), runs=rows)
        print(crf, result[str(crf)]["comparison"], [s["centres"] for s in rows.values()])
    write(base / "trials/encoded.json", result)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if len(sys.argv) > 2:
        score(root, Path(sys.argv[2]))
    else:
        folder = root / "encoded"
        folder.mkdir(exist_ok=False)
        net, model, sha = load(root)
        cut = read(root / "network/cut.json")["choice"]["cut"]
        stage = Stage(root)
        # Determine membership only. Use anonymous tags, never version-specific rules.
        tags = [k for k, v in read(root / "vault/sealed/map.json").items() if v.endswith("/run")]
        for x in (23, 35):
            for t in tags:
                transcode(root, t, x)
                recover(root, t, x, net, model, sha, stage, cut)
        print("CODEC_OK")
