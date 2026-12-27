"""Vision metrics and a pixel-domain control. Run after the comparison is sealed."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import np, digest, arrayfile, rig_at, norm, quant, read, write, VIEWS


def score(e, ea, visible, seen):
    ok = visible & seen
    return dict(
        total=int(e.size),
        visible=int(visible.sum()),
        read=int(ok.sum()),
        false=int((~visible & seen).sum()),
        hidden=int((~visible).sum()),
        recall=float(ok.sum() / max(1, visible.sum())),
        pck8=float((ok & (e <= 8)).sum() / max(1, visible.sum())),
        false_rate=float((~visible & seen).sum() / max(1, (~visible).sum())),
        px=quant(e[ok]),
        guess_px=quant(ea[~visible]),
        false_px=quant(e[~visible & seen]),
    )


def evaluate(base):
    sealed = base / "sealed"
    vault = base / "vault/sealed"
    rig = rig_at(base)
    mapping = read(vault / "map.json")
    cut = read(base / "network/cut.json")["choice"]["cut"]
    results = {}
    pools = {}
    changed = {}
    for tag, source in mapping.items():
        for size in (448, 365):
            name = tag + "_" + str(size) + ".npz"
            raw = arrayfile(sealed / "raw" / name)
            d = arrayfile(sealed / "sync" / name)
            gt = arrayfile(vault / name)
            assert all(
                np.array_equal(raw[k], d[k]) for k in ("uv", "conf", "A", "b", "views", "reader", "film")
            )
            assert str(d["film"]) == digest(sealed / "film" / name)
            assert np.allclose(raw["shutter"], d["seconds"][:, None])
            seen = d["conf"][:, :, :56] >= cut
            e = norm(d["uv"][:, :, :56] - gt["uv"])
            a = norm(d["uv"][:, :, 56:] - gt["uv"])
            visible = gt["visible"]
            for j, view in enumerate(VIEWS):
                args = [v[:, j] for v in (e, a, visible, seen)]
                peak = np.where(args[2] & args[3], args[0], 0)
                f, k = np.unravel_index(peak.argmax(), peak.shape)
                rec = score(*args)
                rec["worst"] = dict(frame=int(f), marker=rig.labels[k], px=float(peak.max()))
                for leg in ("L", "R"):
                    ids = np.array(
                        [
                            rig.names[p] in [n + leg for n in ("Arm", "Radius", "Carpus", "PawF")]
                            for p in rig.bone
                        ]
                    )
                    rec[leg] = score(*(v[:, ids] for v in args))
                results[f"{source}/{size}/{view}"] = rec
                if source.startswith("v10") or source.endswith("/run"):
                    pools.setdefault(f"{size}/{view}", []).append(args)
                    if j < 2:
                        pools.setdefault(f"{size}/pair", []).append(args)
        if source.startswith("v11"):
            ref = next(k for k, v in mapping.items() if v == source.replace("v11", "v10"))
            for size in (448, 365):
                a, b = (f"{t}_{size}.npz" for t in (ref, tag))
                p, q = [arrayfile(sealed / "film" / f)["bgr"] for f in (a, b)]
                delta = (p != q).any(-1).sum((-1, -2))
                u, v = [arrayfile(sealed / "sync" / f) for f in (a, b)]
                if source.endswith("/run"):
                    assert np.all(delta.sum(0) > 0) and np.any(u["uv"] != v["uv"])
                else:
                    assert not delta.any() and all(np.array_equal(u[k], v[k]) for k in ("uv", "conf"))
                changed[f"{source}/{size}"] = dict(
                    pixels=delta.sum(0),
                    distinct_frames=(delta > 0).sum(0),
                    prediction_max_delta=float(norm(u["uv"] - v["uv"]).max()),
                )
    summary = {k: score(*(np.concatenate(x) for x in zip(*parts))) for k, parts in pools.items()}
    write(base / "trials/vision.json", dict(summary=summary, detail=results, repeat=changed, cut=cut))
    print("VISION_OK", summary["448/pair"])


if __name__ == "__main__":
    evaluate(Path(sys.argv[1]))
