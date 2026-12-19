"""Проверка журналов Godot и архива Action01. Игру не запускает."""

import argparse
import re
import struct
import sys
import zlib
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from pairs import loads, read, require

BAD = re.compile(r"(?im)^\s*(?:UI\s|(?:SCRIPT |USER )?(?:ERROR|WARNING):|"
                 r"(?:CHECK )?FAIL(?:ED)?\b|FATAL\b|.*\b(?:fails|failures)[ =]+[1-9])")


def clean_log(path, window=False):
    """Reject diagnostics in any line and require both streams for a windowed run."""
    text = path.read_text(encoding="utf-8-sig").strip()
    if match := BAD.search(text):
        raise ValueError(f"{path.name} · ошибка в строке {text.count(chr(10), 0, match.start()) + 1}")
    if window:
        err, out = Path(str(path) + ".err"), Path(str(path) + ".out")
        require(not err.read_text(encoding="utf-8-sig").strip(), f"{err.name} · непустой stderr")
        require(out.read_text(encoding="utf-8-sig").strip() == text, f"{out.name} · отличается от журнала")
    return text


def log_text(path, result, window=False):
    text = clean_log(path, window)
    lines = text.splitlines()
    require(lines and re.fullmatch(result, lines[-1]), f"{path.name} · нет ожидаемого итога")
    prefix = result.split(" ", 1)[0]
    require(sum(line.startswith(prefix + " ") and
                re.search(r"\b(?:fails|failures)[ =]", line) is not None
                for line in lines) == 1, f"{path.name} · повтор или нет строки результата")
    return text


def verify_run(path, summary, exit_code, window):
    """For a new test, pass its actual process exit code and expected last line."""
    require(exit_code == 0, f"{path.name} · код завершения {exit_code}")
    lines = clean_log(path, window).splitlines()
    require(lines and summary.strip() and lines[-1] == summary and lines.count(summary) == 1,
            f"{path.name} · требуется единственный итог в последней строке")
    return summary


def picture(path, size):
    """Verify captured viewport size and chunk checksums. No image library needed."""
    data = path.read_bytes()
    require(data[:8] == b"\x89PNG\r\n\x1a\n", f"{path.name} · формат")
    pos, pixels = 8, False
    while pos + 12 <= len(data):
        length, kind = struct.unpack_from(">I4s", data, pos)
        end = pos + 8 + length
        require(end + 4 <= len(data) and zlib.crc32(data[pos + 4:end]) == int.from_bytes(data[end:end + 4], "big"),
                f"{path.name} · повреждён блок PNG")
        if pos == 8:
            require(kind == b"IHDR" and length == 13 and struct.unpack_from(">II", data, pos + 8) == size,
                    f"{path.name} · ожидался кадр {size}")
        if kind == b"IDAT" and length:
            pixels = True
        pos = end + 4
        if kind == b"IEND":
            require(pixels and not length and pos == len(data), f"{path.name} · конец PNG")
            return
    raise ValueError(f"{path.name} · неполный PNG")


FRAMES = "01-town 02-home 03-start 04-help 05-hero 06-bag 07-map 08-pause 09-danger 10-fight " \
         "11-after 12-chart 12-detail 13-weights 14-receipt 15-return"
REVIEW = "town0 town1 town2 lift meeting bridge lake mica trace inspect mine ambush orders spell " \
         "bag map weigh pay pier inn hire injured survivor reward post defeat recovery reset"
PATROL = "at-fork fight at-turn at-high at-niche at-bridge at-arch at-bank at-guard at-watch " \
         "at-seam examined at-work defence-0 defence-45 defence-105 loaded record smith"


def window(log, folder, kind, size):
    if kind == "review":
        result, marker, shots = "REVIEW checks 48 failures 0", "REVIEW", REVIEW.split()
    elif kind == "patrol":
        result = r"PATROL 8821 steps / 294\.03s simulated / \d+ms wall; checks 10612 fails 0 kills 31 control 2"
        marker, shots = "SHOT", PATROL.split()
    else:
        count = 20 if kind == "small" else 37
        result = rf"ACTION checks {count} failures 0 draws [1-9]\d*(?:\.\d+)?"
        marker, shots = "FRAME", FRAMES.split()[:8 if kind == "small" else 16]
    text = log_text(log, result, window=True)
    names = re.findall(rf"^{marker} (\S+)", text.rsplit("\n", 1)[0], re.M)
    require(names == shots, f"{log.name} · нарушена последовательность кадров")
    require({p.name for p in folder.glob("*.png")} == {s + ".png" for s in shots},
            f"{folder.name} · недостающие или лишние PNG")
    for name in shots:
        picture(folder / (name + ".png"), size)
    return len(shots)


def probe(folder):
    # Only the throwaway fixtures produced by tests/save_check.gd.
    new, old = read(folder / "probe.json"), read(folder / "probe.json.bak")
    require(read(folder / "broken.json") == {"v": 99} and read(folder / "broken.json.bak") == old,
            "контроль порчи или резервная запись")
    require(old["path_id"] == 0 and new == dict(old, path_id=2), "переход к новому поручению")
    require(new["v"] == 1 and new["day"] == 14 and new["sorties"] == 1 and new["kills"] == 11
            and new["notes"] == {"seam": "rare"} and new["spent"] == {"seam": 0}
            and new["rested"] is True and new["hired"] is True and new["medic"] == 2
            and new["home"] == 1 and new["injury"] == [0] * 6 and new["cargo"] == {},
            "состояние после продажи, постоя и найма")
    amounts = [int(x) for x in re.findall(r"(\d+) м\.", new["receipt"])]
    require(amounts == [112, 16, 16, 80] and sum(amounts[1:]) == amounts[0], "расчёт семи долей")
    require(new["purse"] == 2 + amounts[1] - 8 and new["fund"] == 14 + amounts[2] - 4 - 6 - 3,
            "кошель и казна после услуг")
    return [new["purse"], new["fund"]]


LOGIC = {
    "ground_check": r"RESULT legs 117 metres 22783\.\d+ rays 3000 fails 0 elapsed \d+",
    "guide_check": "GUIDE failures 0",
    "journey_check": "JOURNEY checks 49 fails 0",
    "save_check": "SAVE checks 14 fails 0",
    "battle_check--flank": "BATTLE_RESULT 16267 checks failures=0",
    "actors_check": "ACTORS checks 18 failures 0",
    "foley_check": "FOLEY_RESULT 104 checks failures=0",
}
TRIPS = {
    "expedition_check": ("EXPEDITION_RESULT seam guard true", 8679, 1752, 31,
                         "fork turn high niche bridge arch bank guard watch seam mined end"),
    "errands_check": ("ERRAND_RESULT 1", 4370, 879, 17, "cliff lip pit end"),
    "errands_check--west": ("ERRAND_RESULT 2", 14163, 2841, 26, "gate cut shelf iron hall west ledge first end"),
}


def trip(path, result, ticks, checks, kills, stages):
    text = log_text(path, rf"{result} hz 30 .* ticks {ticks} checks {checks} failures=0")
    events = re.findall(r"^STAGE (\S+) t([\d.]+) kills (\d+) hp (\[.*?\]) .*? cargo (\{.*?\}) ", text, re.M)
    require([e[0] for e in events] == stages.split(), f"{path.name} · этапы маршрута")
    times = [float(e[1]) for e in events]
    require(times == sorted(times) and abs(times[-1] - ticks / 30) <= .051, f"{path.name} · время")
    team = loads(events[-1][3])
    require(len(team) == 6 and min(team) > 0 and int(events[-1][2]) == kills, f"{path.name} · исход боя")
    bags = {e[0]: loads(e[4]) for e in events}
    if result.startswith("EXPEDITION"):
        require(bags["mined"] == bags["end"] == {"rare": 2} and
                re.findall("^SALE .*", text, re.M) == ["SALE 112 wallet 18 fund 30"], "добыча или расчёт")
    elif result == "ERRAND_RESULT 2":
        require(bags["west"] == {"iron": 2} and bags["end"] == {}, "доставка железа")
    return ticks


def action(folder):
    logs = {name: log_text(folder / (name + ".log"), rule) for name, rule in LOGIC.items()}
    legs = re.findall(r"^REACHED id (\d+) quant (\w+) length [1-9]\d* ", logs["guide_check"], re.M)
    require(sorted(legs) == [(i, q) for i in "012" for q in ("false", "true")], "маршруты указателя")
    flank = re.findall(r"^FLANK (\w+) guard (\w+) .* kills 6 of 6 ", logs["battle_check--flank"], re.M)
    require(sorted(flank) == [(k, q) for k in ("dark", "seam") for q in ("false", "true")], "варианты боя")
    mixes = re.findall(r"^MIX (\w+) frames [1-9]\d* peak ([\d.]+) rms ([\d.]+)$", logs["foley_check"], re.M)
    require([m[0] for m in mixes] == ["town", "walking", "combat", "muted"]
            and all(0 < float(rms) <= float(peak) <= 1 for _, peak, rms in mixes[:3])
            and float(mixes[-1][1]) == float(mixes[-1][2]) == 0, "контроль микшера")
    ticks = sum(trip(folder / (name + ".log"), *spec) for name, spec in TRIPS.items())
    screens = sum(window(folder / (name + ".log"), folder / name, name,
                         (1024, 576) if name == "small" else (1600, 900))
                  for name in ("review", "patrol", "full", "small"))
    return {"logs": len(LOGIC) + len(TRIPS) + 4, "png": screens,
            "three_separate_runs_s": round(ticks / 30, 2), "probe_purse_fund": probe(folder / "state")}


def candidate(folder):
    count = window(folder / "logs/candidate-check.log", folder / "frames/candidate-check",
                   "full", (1280, 720))
    return {"png": count, "size": "1280x720"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path, help="папка проверок Action01 или один журнал с --summary")
    cli.add_argument("--summary", help="точная ожидаемая последняя строка отдельного теста")
    cli.add_argument("--exit-code", type=int, help="действительный код завершения отдельного теста")
    cli.add_argument("--window", action="store_true", help="требовать соседние .log.out и .log.err")
    args = cli.parse_args()
    try:
        if args.summary is not None or args.exit_code is not None or args.window:
            if args.summary is None or args.exit_code is None:
                cli.error("для одного журнала нужны --summary и --exit-code")
            print(verify_run(args.path, args.summary, args.exit_code, args.window))
        else:
            print(action(args.path))
    except (OSError, LookupError, TypeError, ValueError, OverflowError, struct.error) as exc:
        sys.exit(f"Проверка остановлена · {exc}")
