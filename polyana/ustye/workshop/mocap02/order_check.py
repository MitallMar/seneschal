"""Distinguish a network with memory from batch-size dependent rounding."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import np, arrayfile, norm, quant, write
from readfilm import read_batch, load


def check(base, tag):
    net, model, sha = load(base)
    images = arrayfile(base / "sealed/film" / (tag + "_448.npz"))["bgr"][:, :2]
    size = len(images)
    result = []
    for pad in (False, True):
        frames = images
        if pad:
            frames = np.concatenate([frames, frames[: (-size) % 8]])
        u, c = read_batch(net, model, frames, True)
        for seed in (918323, 6849):
            order = np.random.default_rng(seed).permutation(size)
            idx = np.r_[order, np.arange(size, len(frames))]
            a, b = read_batch(net, model, frames[idx], True)
            err = norm(a[idx.argsort()] - u)[:size]
            delta = abs(b[idx.argsort()] - c)[:size]
            conf = c[:size, :, :56]
            switched = (conf >= 0.8) != (b[idx.argsort()][:size, :, :56] >= 0.8)
            row = dict(
                fixed=pad,
                seed=seed,
                px=quant(err),
                high=quant(err[:, :, :56][conf >= 0.8]),
                delta=quant(delta),
                changed=int(switched.sum()),
            )
            result.append(row)
            print(pad, seed, row["px"], row["high"], row["changed"], flush=True)
    write(base / "trials/order.json", dict(tag=tag, sha=sha, results=result))


if __name__ == "__main__":
    check(Path(sys.argv[1]), sys.argv[2])
