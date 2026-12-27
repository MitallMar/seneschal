"""One-file local index for the numerical result and verified workstation views."""

from pathlib import Path
import json
import sys
import re


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def build(root, drive):
    results = read(root / "trials/results.json")
    assert not read(drive / "ui.json")["errors"]
    obs = read(root / "Stand/data/index.json")
    shots = {
        "layers": "F2 · Кости и контур",
        "preset-1": "F3 · Опора в выпаде",
        "preset-2": "F4 · Скрытое запястье",
        "preset-3": "F5 · Оборот хвоста",
        "preset-4": "F6 · Дополнительные метки",
        "preset-7": "F9 · Срыв поворота",
        "review": "D · Разбор клипа",
    }
    for key in shots:
        assert (drive / f"{key}.png").is_file()
    gs = (root / "Stand/names.gd").read_text(encoding="utf-8")
    titles = {k: v for k, v in re.findall(r'"(\w+)":"([^"]+)"', gs.split("const NOTES")[0])}
    methods = {
        "stock": "Video2Rig",
        "raw": "Прямой расчёт",
        "filtered": "После фильтра",
        "kin": "Кинематика",
        "lock": "Опора по точке",
        "plate": "Опора по лапе",
    }
    table = {}
    for mode, cases in obs["cases"].items():
        table[mode] = {}
        for clip in cases:
            row = {}
            for k in ["ref", *methods]:
                d = read(root / "measure" / ("clean" if k == "ref" else mode) / clip / (k + ".json"))
                row[k] = [round(d[x][1], 4) for x in ("marker_mm", "angle_deg")] + [
                    round(d["wrist_mm"][2], 3),
                    round(d["drift_mm"], 3),
                    round(d["sole_mm"], 3),
                    d["flags"]["present"]["total"],
                    d["flags"]["new"]["total"],
                    d["flags"]["gone"]["total"],
                ]
            table[mode][clip] = row
    bundle = dict(
        titles=titles,
        methods={"ref": "Исходник", **methods},
        table=table,
        shots=shots,
        url=drive.relative_to(root).as_posix() + "/",
    )
    assert sum(map(len, table.values())) == 137 and results["checks"] == 855
    template = Path(__file__).with_name("guide.html").read_text(encoding="utf-8")
    payload = json.dumps(bundle, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    assert "</script" not in payload.lower()
    (root / "index.html").write_text(template.replace("/*RESULT*/{}", payload), encoding="utf-8")


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
