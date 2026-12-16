"""Derive a single variant, retaining the stage 2 control and all tracks."""

import copy
import json
import math
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
src = Path(sys.argv[1]).resolve(strict=True)
assert src != here / "scene.json"
scene = json.loads(src.read_text(encoding="utf-8"))
baseline = scene["layers"]["original"]
assert len(baseline) == 158
assert baseline[8] == [-12, -10.8, 0.2432, 1.58, "pine_giant"]
section = json.loads((here / "section.json").read_text())["sections"]["95"]
diameter = math.ceil(max(section["dx"], section["dy"])) / 100
assert diameter == 0.73
variant = copy.deepcopy(baseline)
variant[8][3] = diameter
assert [i for i, (a, b) in enumerate(zip(baseline, variant)) if a != b] == [8]
scene["layers"] = dict(original=baseline, pine08=variant)
(here / "scene.json").write_text(json.dumps(scene), encoding="utf-8")
