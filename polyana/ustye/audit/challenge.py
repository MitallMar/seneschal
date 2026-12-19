"""Намеренные ошибки на копиях реальных данных только в памяти."""

import argparse
import io
import json
import sys
from pathlib import Path
from unittest.mock import patch

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from check import jobs
from pairs import require


def replace(a, b):
    return lambda data: data.replace(a.encode(), b.encode(), 1)


def change(keys, value):
    def edit(data):
        obj = json.loads(data)
        target = obj
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
        return json.dumps(obj).encode()
    return edit


def examples(root, qa, exe, art):
    def lab(name, path):
        return root / f"u19-{name}/out/stage2" / path

    project = root / "Action01/release-project"
    flight = root / "Action01/qa/pass-01"
    yield "atlas", lab("atlas", "field.json"), change(["animals", "atlas_scrape", "diet"], []), "открытые поля"
    yield "combat", lab("combat", "field-final/all.jsonl"), replace('"delivered": 67973', '"delivered": 1'), "баланс груза"
    yield "combat", lab("combat", "field-final/all.jsonl"), lambda b: b.split(b"\n", 1)[1], "пропущено"
    yield "world", lab("world", "paired.json"), change(["pairs", 0, "empty"], 99999), "рейсы"
    yield "classes", lab("classes", "catalog.json"), change(["arts", 0, "combo"], "?"), "связка"
    yield "depth", lab("depth", "careers.json"), change([1, "horizon"], 30), "повтор случая"
    yield "charts", lab("charts", "years.json"), change(["data", 0, "payments"], -1), "оплата"
    yield "prologue", lab("prologue", "links.json"), change([0, "a"], "ghost"), "ссылка на спутника"
    yield "dara", lab("charts", "exchange.json"), change(["event", "delivered_at_s"], 108001), "другая просьба"
    yield "routes", root / "Route05/series/result/series.jsonl", replace('"accepted":true', '"accepted":false'), "отклонённая"
    yield "roads", root / "Layer02/verified/roads.csv", replace("684,0,1,1,1,1,1,", "684,0,1,1,1,1,0,"), "туда и обратно"
    yield "action", flight / "full.log.err", lambda _: b"ERROR: resources still in use", "stderr"
    yield "action", flight / "review.log.out", lambda b: b[:-8], "отличается от журнала"
    yield "action", flight / "guide_check.log", replace("id 1 quant true", "id 1 quant false"), "указателя"
    yield "action", flight / "errands_check--west.log", replace("ERRAND_RESULT 2", "ERRAND_RESULT 1"), "итога"
    yield "action", flight / "state/probe.json", change(["purse"], 26), "новому поручению"
    yield "action", flight / "state/broken.json.bak", change(["path_id"], 2), "резервная"
    yield "candidate", root / "Action01/frames/candidate-check/15-return.png", lambda b: b[:-12], "неполный PNG"
    yield "level", project / "level.bin", replace('"depth":1', '"depth":4'), "ярус"
    yield "interface", root / "RPG01/logs/packaged.log", replace("clicks=31", "clicks=30"), "итог интерфейса"
    yield "art", project / "ui/inn.png", lambda b: b[:-8], "площадь"
    yield "art", art / "Tripo02/Quilted/Wardrobe/Moss.tres", replace("pattern = 2", "pattern = 3"), "отделка"
    yield "sources", project / "campaign.gd", lambda b: b + b"\n", "campaign.gd"
    yield "economy", qa / "Economy06/result/goods.csv", replace("main,1847,rock,0", "main,1847,rock,1"), "движение товара"
    yield "movement", qa / "Auto05/review/task1/0.jsonl", replace('"jump":0.06417', '"jump":0.46417'), "шаг"
    yield "release", exe, lambda b: b[:8], "SHA-256"


def run(root, qa, game, exe, art):
    checks = jobs(root, qa, game, exe, art)
    # First require a valid baseline. A broken or missing archive must not pass a negative test.
    for fun, *args in checks.values():
        fun(*args)
    original = Path.open
    total = 0
    for name, file, edit, reason in examples(root, qa, exe, art):
        with file.open("rb") as stream:
            before = stream.read(1024) if name == "release" else stream.read()
        changed = edit(before)
        require(changed != before, f"{name} · тест не изменил вход")

        def substitute(path, mode="r", *args, **kwargs):
            if path != file:
                return original(path, mode, *args, **kwargs)
            if mode == "rb":
                return io.BytesIO(changed)
            require(mode == "r", "только чтение")
            return io.StringIO(changed.decode("utf-8-sig"))

        fun, *args = checks[name]
        with patch.object(Path, "open", substitute):
            try:
                fun(*args)
            except ValueError as exc:
                require(reason in str(exc), f"{name} · неожиданная причина {exc}")
            else:
                raise ValueError(f"{name} · пропущено повреждение {file.name}")
        total += 1
        print(f"OK · {name} · {file.name} · {reason}")
    print(f"Отклонено намеренных повреждений · {total}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    for arg in ("qa", "game", "exe", "art"):
        parser.add_argument("--" + arg, type=Path, required=True)
    run(**vars(parser.parse_args()))
