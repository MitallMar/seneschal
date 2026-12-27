"""Check a finished lab, rebuild only the small public table when requested."""

import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import np, read, write, digest, HERE, CLIPS, arrayfile
from engine02 import VERSIONS, PROFILES
from series import methods
from observations import MODES


def table(root):
    results = read(root / "trials/totals.json")
    runs = read(root / "trials/run.json")
    seams = read(root / "trials/seams.json")
    rows = [
        [
            "mode",
            "method",
            "samples",
            "position_p50_mm",
            "position_p95_mm",
            "position_peak_mm",
            "keys_p95_mm",
            "between_p95_mm",
            "global_p50_deg",
            "global_p95_deg",
            "local_p95_deg",
            "peak_step_deg",
            "max_slip_mm",
            "min_sole_mm",
            "new_cross",
            "kept_cross",
            "gone_cross",
            "new_bend",
            "kept_bend",
            "gone_bend",
            "old_deg_20.75",
            "old_deg_3",
            "old_deg_9",
            "new_deg_20.75",
            "new_deg_3",
            "new_deg_9",
            "extension_gain_mm",
            "left_p95_deg",
            "flag10",
            "flag11",
            "contrast",
            "timing",
            "run10_seam_mm",
            "run11_seam_mm",
            "clips_within_limits",
        ]
    ]
    for label, d in results.items():
        r = runs[label]
        row = [
            *label.split("/"),
            d["ticks"],
            *d["centres"],
            d["keys"][1],
            d["between"][1],
            d["deg"][0],
            d["deg"][1],
            d["local_deg"][1],
            d["jump"],
            d["drift"],
            d["floor"],
            *(
                d["flags"][state][metric]
                for metric in ("cross", "bend")
                for state in ("new", "kept", "gone")
            ),
            *r["angles10"],
            *r["angles11"],
            r["gain_mm"],
            r["left95"],
            r["phase10"]["flag"] or "NA",
            r["phase11"]["flag"] or "NA",
            int(r["pass_contrast"]),
            int(r["pass_timing"]),
            *(seams[v + "/" + label]["run"]["mm"] for v in ("v10", "v11")),
            sum(d["acceptable"]),
        ]
        assert len(row) == len(rows[0])
        rows.append([round(x, 4) if type(x) is float else x for x in row])
    assert len(rows) == 74
    return rows


def release(root, movie, save_csv):
    frozen = read(root / "trials/freeze.json")
    assert all(digest(HERE / k) == h for k, h in frozen["files"].items())
    assert digest(root / "network/reader.pt") == frozen["net"] == read(root / "sealed/reader.json")["sha"]
    lib = read(root / "Stand/data/index.json")
    sizes = {}
    for ver, (name, glb, motion) in VERSIONS.items():
        assert digest(root / "Stand/Hound" / (name + ".glb")) == digest(root / ver / "Hound.glb") == glb
        assert digest(root / "Stand/Hound" / (name + ".glb.import")) == PROFILES[name]
        assert (
            digest(root / "Stand/Hound" / (ver + ".json")) == digest(root / ver / "motion.json") == motion
        )
        assert digest(root / ver / "Hound.blend") == read(root / (ver + ".json"))["sha256"]["Hound.blend"]
        assert set(lib[ver]["cases"]) == set(MODES)
        for mode, group in lib[ver]["cases"].items():
            assert set(group) == set(CLIPS)
            for clip, rec in group.items():
                target = root / "Stand/data" / ver / mode / (clip + ".bin")
                assert digest(root / "sealed/obs" / mode / (rec["tag"] + ".npz")) == rec["id"]
                assert target.stat().st_size == rec["keys"] * 32 * 7 * 4 * len(methods(mode))
                assert set(rec["offset"]) == set(methods(mode))
    for label, filename in (("transfer", "Capture"), ("linked", "Assembly")):
        rec = read(root / "trials" / (label + ".json"))
        assert digest(root / filename / "Hound/Hound.glb") == rec["glb"]
    blender = read(root / "trials/blender.json")
    takes = read(root / "Capture/takes.json")["takes"]
    errors = []
    for take, d in takes.items():
        ver, m, c, k = d["key"].split("/")
        wrist = arrayfile(root / "measure" / ver / c / m / (k + ".npz"))["wrist"][::4, 1]
        errors.extend(abs(np.array(blender[take]) - wrist))
    assert len(errors) == 341 and max(errors) < 0.01
    decoded = read(movie / "decoded.json")
    assert digest(root / "Захват.mp4") == decoded["video_sha"] and decoded["decoded"] == 1696
    logs = {}
    for path in sorted((root / "logs").glob("*window-drive")):
        if not (path / "process.json").exists():
            continue
        code = read(path / "process.json")["code"]
        msg = (path / "stdout.txt").read_text(encoding="utf-8")
        if code == 0 and "RESULT PASS checks=2388 screenshots=20" in msg:
            assert not (path / "stderr.txt").stat().st_size
            from PIL import Image

            with Image.open(path / "first.png") as im:
                sizes[im.width] = im.height
                logs[im.width] = path.name
    assert sizes == {1280: 720, 1440: 810, 1920: 1080}
    assert (root / "Гончая — MoCap02.lnk").is_file()
    rows = table(root)
    table_file = root / "trials/RESULTS.csv" if save_csv else HERE / "RESULTS.csv"
    if save_csv:
        with table_file.open("w", encoding="utf-8", newline="") as file:
            csv.writer(file, lineterminator="\n").writerows(rows)
    with table_file.open(encoding="utf-8") as file:
        assert list(csv.reader(file)) == [list(map(str, row)) for row in rows]
    print("RELEASE_OK", len(rows) - 1, len(errors), max(errors), logs)
    write(
        root / "trials/release.json",
        dict(
            ui=logs,
            angles=len(errors),
            blender_max_deg=float(max(errors)),
            video=decoded["video_sha"],
            rows=digest(table_file),
        ),
    )


if __name__ == "__main__":
    release(Path(sys.argv[1]), Path(sys.argv[2]), "--table" in sys.argv)
