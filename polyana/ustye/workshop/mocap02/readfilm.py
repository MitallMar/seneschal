"""Frozen neural reader. No frame reference, version or path enters the network."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import VIEWS, arrayfile, cameras, digest, norm, np, read, save, write
import time
import cv2
import torch
from learn import boot, infer, Corpus, assessment


def load(base, provisional=False):
    net, model = boot(base)
    folder = base / "network"
    history = read(folder / "history.json")
    file = folder / "reader.pt"
    sha = digest(file)
    if not provisional:
        assert history["sha"] == sha and history["records"][-1]["step"] == history["steps"]
    ck = torch.load(file, map_location="cpu", weights_only=True)
    assert ck["kps"] == digest(base / "fixture/keypoints.json")
    model.load_state_dict(ck["model"])
    model.eval()
    return net, model, sha


def read_batch(net, model, bgr, tta=False):
    n, v, h, w, ch = bgr.shape
    assert h == w and ch == 3 and bgr.dtype == np.uint8
    flat = bgr.reshape(-1, h, w, 3)
    all_u = []
    all_c = []
    if h != 448:
        flat = np.stack([cv2.resize(img, (448, 448), interpolation=cv2.INTER_LINEAR) for img in flat])
    for dx, dy in [(0, 0), (2, 2), (-2, -2), (3, -3), (-3, 3)] if tta else [(0, 0)]:
        frames = flat if dx == dy == 0 else np.roll(flat, (dy, dx), axis=(1, 2))
        pred = [
            infer(net, model, torch.as_tensor(frames[i : i + 16], device="cuda"))
            for i in range(0, len(flat), 16)
        ]
        u, c = [np.concatenate(rows) for rows in zip(*pred)]
        all_u.append((u - [dx, dy]) * h / 448)
        all_c.append(c)
    U = np.stack(all_u)
    C = np.stack(all_c)
    med = np.median(U, axis=0)
    wgt = np.maximum(C, 0.05) / (1 + (norm(U - med) / 4) ** 2)
    uv = (U * wgt[..., None]).sum(0) / wgt.sum(0)[..., None]
    return uv.reshape(n, v, 112, 2), C.mean(0).reshape(n, v, 112)


def sync(raw, target):
    # Nearest shutter within 1/4 frame. No interpolation gets recorded as detection.
    times = raw["shutter"]
    if not np.all(np.diff(times, axis=0) > 0) or not np.isfinite(times).all():
        raise ValueError("Invalid shutters")
    dist = abs(times[None] - target[:, None, None])
    sel = dist.argmin(1)
    valid = dist.min(1) < 1 / 240
    rows = sel, np.arange(len(sel[0]))
    u, c = raw["uv"][rows].copy(), raw["conf"][rows].copy()
    u[~valid] = 0
    c[~valid] = 0
    return dict(uv=u, conf=c, source_row=np.where(valid, sel, -1), valid=valid, seconds=target)


def run(base, bank, provisional=False, tta=True):
    setup = time.perf_counter()
    if provisional and bank != "dev":
        raise ValueError("Only development films may use an interim checkpoint")
    net, model, sha = load(base, provisional)
    infer(net, model, torch.zeros((16, 448, 448, 3), device="cuda", dtype=torch.uint8))
    folder = base / bank
    films = read(folder / "films.json")
    stats = dict(setup_s=time.perf_counter() - setup, sha=sha, tta=tta, times={})
    for tag in films:
        for size in (448, 365):
            name = f"{tag}_{size}.npz"
            source = folder / "film" / name
            assert digest(source) == films[tag][str(size)]
            d = arrayfile(source)
            assert set(d) == {"bgr", "A", "b", "views", "shutter"}
            n = len(d["bgr"])
            assert d["views"].tolist() == VIEWS and d["bgr"].shape == (n, 3, size, size, 3)
            A, b, _ = cameras(size)
            assert np.allclose(A, d["A"]) and np.allclose(b, d["b"])
            t = time.perf_counter()
            u, c = read_batch(net, model, d["bgr"], tta)
            stats["times"][name] = time.perf_counter() - t
            raw = dict(uv=u, conf=c, shutter=d["shutter"])
            meta = dict(A=A, b=b, views=VIEWS, reader=sha, size=size, film=digest(source))
            save(folder / "raw" / name, **raw, **meta)
            aligned = sync(raw, np.arange(n) / 60)
            assert np.array_equal(aligned["uv"], u) and aligned["valid"].all()
            save(folder / "sync" / name, **aligned, **meta)
            print(name, n, round(stats["times"][name], 3), flush=True)
    stats.update(
        alloc_MiB=torch.cuda.max_memory_allocated() // 2**20,
        reserved_MiB=torch.cuda.max_memory_reserved() // 2**20,
    )
    write(folder / "reader.json", stats)
    print("READ_OK", len(films), sha)


def independent(base, part):
    assert part in ("valid", "check")
    net, model, sha = load(base)
    data = Corpus(base, part)
    table = {}
    for tta in (False, True):
        vals = []
        for i in range(0, len(data.indices), 16):
            img, u, v = data.batch(data.indices[i : i + 16])
            a, c = read_batch(net, model, img.cpu().numpy()[:, None], tta)
            vals.append((a[:, 0], c[:, 0], u.cpu().numpy(), v.cpu().numpy()))
        pred = tuple(np.concatenate(x) for x in zip(*vals))
        table[str(tta)] = {str(cut): assessment(*pred, cut) for cut in (0.25, 0.35, 0.45, 0.5, 0.55, 0.65)}
        save(
            base / "network" / f"{part}_{int(tta)}.npz",
            uv=pred[0],
            conf=pred[1],
            target=pred[2],
            visible=pred[3],
        )
    write(base / "network" / (part + ".json"), dict(sha=sha, conditions=table))
    print("INDEPENDENT", part, table["True"]["0.5"])


if __name__ == "__main__":
    base = Path(sys.argv[1])
    if sys.argv[2] in ("valid", "check"):
        independent(base, sys.argv[2])
    else:
        run(base, sys.argv[2], "--interim" in sys.argv, "--single" not in sys.argv)
