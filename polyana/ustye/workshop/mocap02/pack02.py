"""Open the key only after the blind series has finished. Pack every candidate for Godot."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import CLIPS, arrayfile, digest, np, read, rig_at, write
from series import methods
from pack import tracks
from engine02 import VERSIONS
from observations import MODES, load


def pack(base, refonly=False):
    bank = base / "sealed"
    out = base / "Stand/data"
    out.mkdir(exist_ok=True, parents=True)
    rig = rig_at(base)
    library = {}
    for ver, (name, hg, hm) in VERSIONS.items():
        assert digest(base / ver / "Hound.glb") == hg and digest(base / ver / "motion.json") == hm
        library[ver] = dict(bones=rig.names, version=ver, file=name, cases={})
    if not refonly:
        unique = read(bank / "unique.json")
        mapping = read(base / "vault/sealed/map.json")
        assert set(unique) == set(mapping) and sorted(mapping.values()) == sorted(
            v + "/" + n for v in library for n in CLIPS
        )
        for tag, item in mapping.items():
            ver, clip = item.split("/")
            key = unique[tag]
            for mode in MODES:
                src = bank / "obs" / mode / (tag + ".npz")
                obs_id = digest(src)
                d = load(src, rig)
                n = len(d["seconds"])
                assert digest(bank / "obs" / mode / (key + ".npz")) == obs_id
                assert (mode in ("occ", "perfect")) == (str(d["reader"]) == "ORACLE")
                meta = dict(
                    tag=tag, solve=key, id=obs_id, keys=n, offset={}, size=int(d["size"]), views=d["views"]
                )
                folder = out / ver / mode
                folder.mkdir(parents=True, exist_ok=True)
                with (folder / (clip + ".bin")).open("wb") as stream:
                    for m in methods(mode):
                        sol = arrayfile(bank / "solve" / mode / key / (m + ".npz"))
                        if str(sol["obs"]) != obs_id:
                            raise ValueError(f"{mode}/{tag}/{m} input mismatch")
                        buf = tracks(rig, sol["G"], sol["P"])
                        assert buf.shape == (n, 32, 7) and np.isfinite(buf).all()
                        meta["offset"][m] = stream.tell()
                        stream.write(buf.tobytes())
                library[ver]["cases"].setdefault(mode, {})[clip] = meta
    write(out / "index.json", library)
    print(
        "PACK_OK",
        sum(
            len(c["offset"])
            for lib in library.values()
            for case in lib["cases"].values()
            for c in case.values()
        ),
    )


if __name__ == "__main__":
    pack(Path(sys.argv[1]), "--refs" in sys.argv)
