"""Resolve a shared action against measured rest directions and sparse form-specific cues.
The motion solver receives only the resulting score and this animal's own Body instance.
"""

from copy import deepcopy

from kinetic import fade
from morph import HERE, LEGS, np, read


def resolve(body, score=None, profile=None):
    s = deepcopy(score) if score is not None else read(HERE / "over.json")
    data = read(HERE / "fit.json")
    cfg = profile if profile is not None else data[body.kind]
    if not cfg:
        return s
    for leg in LEGS:
        ray = np.diff(body.r[body.chain[leg]], axis=0)
        pitch = np.rad2deg(np.arctan2(-ray[:, 2], -ray[:, 1]))
        offset = (data["sagittal_reference"][leg[0]] - pitch) * cfg.get("rest_compensation", 0)
        for row in s["limbs"][leg]:
            row[1:4] = (row[1:4] + offset).tolist()
    s["entry"] = cfg.get("entry", s["entry"])
    s["onsets"] = cfg.get("onsets", {})
    for leg, delta in cfg.get("first_lower", {}).items():
        s["limbs"][leg][0][2] += delta
    for cue in s["timing"][1:]:
        cue[1] += cfg.get("settle_clock", 0)
    for cue, value in zip(s["tail"], cfg.get("yaw_tail", [])):
        cue[3] = value
    if "tail_curl" in cfg:
        s["tail"][3][1] += cfg["tail_curl"]
    for row in s["neck"]:
        row[3:6] = (np.array(row[3:6]) * cfg.get("head_gain", [1, 1, 1])).tolist()
        if 5 < row[0] < 121:
            row[7] -= cfg.get("ear_clearance", 0)
    support = s["support"]
    for role in ["edges", "steps"]:
        for leg, values in cfg.get(role, {}).items():
            support[role][leg].update(deepcopy(values))
    for leg, a, z, delta in cfg.get("splay_cues", []):
        for row in s["limbs"][leg]:
            if a <= row[0] <= z:
                row[5] += delta
    for leg, a, z, angle, offset in cfg.get("reach_cues", []):
        for row in s["limbs"][leg]:
            if a <= row[0] <= z:
                row[1] += angle
                row[7] += offset
    for leg, a, z, delta in cfg.get("swivel_change", []):
        for row in support["steps"][leg]["swivel"]:
            if a <= row[0] <= z:
                row[1] += delta
    if "rise_steer" in cfg:
        support["steer"] = cfg["rise_steer"]
    for row, pitch in zip(support["rise"], cfg.get("rise_pitch", [])):
        row[2] = pitch
    if "forward" in cfg:
        a, z, scale = cfg["forward"]
        for row in support["position"]:
            row[2] -= scale * float(fade(row[0], a, z))
    return s
