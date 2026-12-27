"""Additional experiment outside the frozen comparison. Match channel ranges using
the neutral background and bright unsaturated percentiles of random validation renders.
No reference pose, session key or known colour transform is supplied to correct().
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import np, arrayfile, read, write, rig_at, norm, quant
from learn import Corpus
from readfilm import read_batch, load
from stress import alter
from observations import choose
from motionfit import construct, rays
from bundle import bundle
from quality import score


def colour_scale(images):
    # The stage has a constant background. Sample its corner only, then use
    # foreground quantiles so the changing projected area does not drive the fit.
    bg = np.median(images[:, 0, 0], axis=0)
    sample = images[:, ::2, ::2].reshape(-1, 3)
    fg = sample[norm(sample - bg) > 46]
    bright = np.percentile(fg, [82, 86, 90, 92, 94, 96, 98, 99, 99.5, 99.9], axis=0)
    return bg, bright


def correct(images, ref):
    zero, high = ref
    bg, white = colour_scale(images[::3].reshape(-1, 448, 448, 3))
    gains = (white - bg) / np.maximum(1, high - zero)
    scale = np.array([np.median(gains[white[:, i] < 254, i]) for i in range(3)])
    assert np.isfinite(scale).all() and (scale > 0.3).all()
    # Quantize once, after inversion. Clipped values cannot be recovered.
    restored = np.rint(
        (images.astype(np.float32) - bg.astype(np.float32)) / scale.astype(np.float32)
        + zero.astype(np.float32)
    )
    return restored.clip(0, 255).astype(np.uint8), scale


def main(root):
    net, model, sha = load(root)
    cut = read(root / "network/cut.json")["choice"]["cut"]
    data = Corpus(root, "valid")
    ref = colour_scale(np.stack([data.image(k) for k in data.indices[:240] if k % 3 != 2]))
    rig = rig_at(root)
    result = {}
    for tag in ("c00", "c01"):
        f = tag + "_448.npz"
        d = arrayfile(root / "dev/film" / f)
        target = arrayfile(root / "vault/dev" / f)
        gt = arrayfile(root / "vault/dev" / (tag + ".npz"))
        for mode in ("clean", "warm"):
            film = alter(d["bgr"][:, :2], mode)
            fixed, scale = correct(film, ref)
            u, c = read_batch(net, model, fixed, True)
            obs = choose(
                rig,
                dict(
                    uv=u,
                    conf=c,
                    valid=np.ones(c.shape[:2], bool),
                    A=d["A"][:2],
                    b=d["b"][:2],
                    views=d["views"][:2],
                    size=448,
                    reader=sha,
                    seconds=d["shutter"][:, 0],
                ),
                "pair",
                cut,
            )
            error = norm(u[:, :, :56] - target["uv"][:, :2])
            alt = norm(u[:, :, 56:] - target["uv"][:, :2])
            rec = score(error, alt, target["visible"][:, :2], obs["seen"])
            G, P = construct(rig, rays(rig, obs, "filtered"), True)
            G, P = bundle(rig, obs, G, P)
            rec.update(scale=scale, centres=quant(norm(P[:, 1:] - gt["P"][:, 1:]) * 1000))
            result[tag + "/" + mode] = rec
            print(tag, mode, scale, round(rec["pck8"], 3), round(rec["centres"][1], 2), flush=True)
    write(root / "trials/colour.json", result)
    print("COLOUR_OK")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
