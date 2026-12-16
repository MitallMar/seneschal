import json, statistics
from pathlib import Path

w = Path(__file__).resolve().parent
for mode in ("B", "reuse2"):
    data = json.loads((w / "restored" / ("play" + mode + ".json")).read_text())
    assert [s["kind"] for s in data] == ["pin", "python", "python", "pin"]
    for k in ("pin", "python"):
        rows = [
            row for session in data if session["kind"] == k for row in session["rows"]
        ]
        assert [x[1] for x in rows] == [False, False, True, False] * 2
        print(
            mode,
            k,
            "medians ms",
            *[
                round(statistics.median(row[i] for row in rows) * 1000, 2)
                for i in (2, 3)
            ],
        )
