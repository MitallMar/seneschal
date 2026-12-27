"""Only compact, frame-addressable measurements go to the workstation."""

from pathlib import Path
import sys
import json
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import read, FOCUS
from pack import METHODS


def build(base):
    data = base / "Stand/data"
    completed = 0
    expected = read(base / "measure/coverage.json")["sets"]
    for clip, mode in read(base / "obs/cases.json"):
        assert (data / mode / f"{clip}.bin").is_file()
        show = {}
        for label in ["ref", *METHODS]:
            path = base / "measure" / ("clean" if label == "ref" else mode) / clip
            record = read(path / (label + ".json"))
            with np.load(path / (label + ".npz")) as s:
                rows = np.column_stack(
                    [
                        s["marker"].max(1),
                        s["fore"][:, :, 1:3].max((1, 2)),
                        s["fore"][:, :, 4].max(1),
                        s["deg"].max(1),
                        s["drift"].max(1),
                        s["fang"],
                        s["sole"].max(1),
                        s["flags"],
                        s["mm"].argmax(1) + 1,
                        s["deg"].argmax(1) + 1,
                        s["pairs"].sum(1),
                    ]
                )
                show[label] = dict(
                    rows=rows.round(4).tolist(), flags=record["flags"], peaks=rows[:, :7].argmax(0).tolist()
                )
        n = len(show["ref"]["rows"])
        show["focus"] = FOCUS.get(clip, n // 8)
        out = data / mode / (clip + ".json")
        out.write_text(json.dumps(show, separators=(",", ":"), allow_nan=False), encoding="utf-8")
        completed += 1
    assert 33 + completed * len(METHODS) == expected
    print("UI_DATA_OK", completed)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
