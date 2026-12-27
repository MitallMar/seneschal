"""Local readout for the author. All charts, data and films stay on the PC."""

from pathlib import Path
import sys
import json
import shutil

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import read, HERE


def build(root, drive):
    t = root / "trials"
    results = read(t / "results.json")
    data = {}
    for code, r in results.items():
        v, m, c, k = code.split("/")
        if v == "v11" and c != "run":
            continue
        label = v if c == "run" else c
        data.setdefault(label, {}).setdefault(m, {})[k] = [
            r["centres"][1],
            r["centres"][2],
            r["angles"][0],
            r["drift_mm"],
            r["floor_mm"],
            r["flags"]["new"]["cross"],
            r["flags"]["kept"]["cross"],
            r["flags"]["gone"]["cross"],
            r["worst_position"]["bone"],
            r["worst_position"]["frame"],
        ]
    viewer = root / "Показ"
    viewer.mkdir(exist_ok=True)
    for k in ("first", "pixels", "f5", "f6", "f7", "f8"):
        shutil.copyfile(drive / (k + ".png"), viewer / (k + ".png"))
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False)
    text = (HERE / "guide.html").read_text(encoding="utf-8").replace("__ROWS__", payload)
    (root / "index.html").write_text(text, encoding="utf-8")
    (root / "Коротко.txt").write_text(
        "Гончая · Захват 02\n\n"
        "Открыть Захват.mp4 либо ярлык «Гончая — MoCap02». В index.html доступны измерения.\n"
        "F4 — два захвата, 1–3 — фазы, F5 — срыв в обороте, F6 и F7 — касание, F8 — версии из GLB.\n"
        "Tab — сменить сравнение, I — снимки, Пробел — пуск, стрелки — кадр, Shift — четверть.\n\n"
        "Capture/Hound/Hound.glb — шесть восстановлений с трёх видов. Перенос и поворот уже внутри.\n"
        "Assembly/Hound/Hound.glb — стыки внутри шестёрки. Внешний путь из Assembly/routes.json нужен один раз.\n"
        "В пути четыре числа на ключ. Секунды, X, Z в метрах Godot, угол вокруг +Y в радианах. Интерполировать без сворачивания угла.\n"
        "Для Godot 4.8 задать 60 Гц и отключить оптимизатор. Сохранить дорожки положения костей.\n"
        "Это лабораторные движения. С остальными клипами библиотеки стыки ещё не согласованы.\n",
        encoding="utf-8-sig",
    )
    print("GUIDE_OK", len(results), len(data))


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
