"""Recount paths in the written LYR2 headers, separately from benchmark timings."""
import json
import sys
from pathlib import Path


def check(folder):
    results = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    n_frames = n_trips = n_paths = 0
    for row in results["rows"]:
        name = f'{row["seed"]}-{row["depth"]}'
        with (folder / name / (name + ".lyr")).open("rb") as stream:
            if stream.read(4) != b"LYR2":
                raise ValueError(name)
            data = json.loads(stream.read(int.from_bytes(stream.read(4), "little")))
        for frame, measured in zip(data["frames"], row["frames"], strict=True):
            marks = {p["id"]: p["cell"] for p in frame["marks"]}
            if frame["stamp"] != measured["stamp"]:
                raise ValueError(name)
            n_frames += 1
            for trip, count in zip(frame["trips"], measured["routes"], strict=True):
                if len(trip["paths"]) != count or count < trip["need"]:
                    raise ValueError((name, trip["to"], count))
                n_trips += 1
                for path in trip["paths"]:
                    cells = path["cells"]
                    if (cells[0] != marks[trip["from"]] or cells[-1] != marks[trip["to"]]
                            or path["seconds"] <= 0):
                        raise ValueError((name, trip["to"], frame["epoch"]))
                    n_paths += 1
    if n_frames != results["frames"] or len(results["rows"]) != 30:
        raise ValueError(folder)
    print(folder.name, n_frames, n_trips, n_paths)


for arg in sys.argv[1:]:
    check(Path(arg))
