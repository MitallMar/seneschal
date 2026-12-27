"""Lossless event intervals and example selection for one frozen archive."""
from collections import Counter
import json
from statistics import median

from motion import check, measure, np, VERSION

LABELS = {0: "Нет признаков", 1: "У пальцев", 2: "У запястья", 4: "Сгиб",
          5: "Сгиб и пальцы", 6: "Сгиб и запястье"}
CONTROLS = (("run", "R", 22, 6), ("trot", "L", 26, 4), ("strike", "L", 11, 1),
            ("alert", "R", 25, 0))


def intervals(flags, loop=False):
    """Maximal equal, nonzero runs. A start greater than end crosses the loop seam."""
    out = []
    for i, value in enumerate(flags):
        if not value:
            continue
        if i and flags[i-1] == value:
            out[-1][1] = i
        else:
            out.append([i, i, int(value)])
    if loop and len(out) > 1 and flags[0] and flags[0] == flags[-1]:
        out[0][0] = out.pop()[0]
    return out


def ticks(a, b, n):
    if a <= b:
        return list(range(a, b+1))
    return list(range(a, n)) + list(range(b+1))


def samples(data, old=False):
    """Rebuild the angles and contact windows, match all archived thresholds."""
    tag, stage = ("Original", "before") if old else ("Hound02", "after")
    rows = {}
    counts = {}
    for name in sorted(data.cross[tag]):
        n = data.clips[name][1]
        total = 0
        check(set(data.cross[tag][name]) == set("LR"), "Missing side")
        for s in "LR":
            ref = data.survey[name][s][stage]
            p, stance, drift = data.chain(name, s, old)
            angle, back, score, eligible = measure(p, stance)
            for limit in (55, 60, 65, 70):
                runs = intervals(eligible & (score >= limit))
                check([[a/4, b/4] for a, b, _ in runs] == ref["double"][str(limit)],
                      f"Angle mismatch {name} {s} {limit}")
            bend = eligible & (score >= 60)
            check(int(bend.sum()) == ref["double_count"], "Angle count")
            count = np.zeros(n, int)
            flags = bend.astype(int) * 4
            for frame, pairs, first, second in data.cross[tag][name][s]:
                k = round(frame*4)
                check(k/4 == frame and 0 <= k < n and pairs > 0 and not count[k], "Bad intersection")
                count[k] = pairs
                # Verified for this dataset by checking every pair with geometry.py.
                low = round(float(data.vertices[first+second, 1].min()) * 1000)
                flags[k] |= 1 if low < 119 else 2
            total += int(np.count_nonzero(count))
            if not old:
                card = data.cards[name]
                check(card["frames"][s] == ref["double"]["60"] and
                      card["cross"]["LR".index(s)] == np.count_nonzero(count), f"Card {name}")
            rows[name, s] = dict(points=p, stance=stance, drift=drift, angle=angle, back=back,
                                 score=score, eligible=eligible, count=count, flags=flags,
                                 loop=data.book["clips"][name]["loop"])
        if total:
            counts[name] = [total, 0]
    check(counts == data.confirm[tag], "Confirmation coverage")
    if not old:
        for name, s, frame, code in CONTROLS:
            check(rows[name, s]["flags"][4*frame] == code, f"Control {name}")
    return rows


def episodes(rows):
    out = []
    for (name, s), row in rows.items():
        flags = row["flags"]
        for a, b, code in intervals(flags, row["loop"]):
            indices = ticks(a, b, len(flags))
            # Bends are ranked by the weaker of four required angles.
            # Crossings by pair count. In a combined event keep both maxima.
            def peak(field):
                return max(indices, key=lambda k: row[field][k])
            k = peak("count" if code & 3 else "score")
            out.append(dict(clip=name, side=s, a=a, b=b, code=code, samples=len(indices), k=k,
                            severity=int(row["count"][k]) if code & 3 else float(row["score"][k]),
                            angle_peak=peak("score") if code & 4 else None))
    return out


def examples(events):
    result = {}
    for code in sorted({e["code"] for e in events}):
        ix = [i for i, e in enumerate(events) if e["code"] == code]
        level = median(events[i]["severity"] for i in ix)
        length = median(events[i]["samples"] for i in ix)
        worst = max(ix, key=lambda i: (events[i]["severity"], events[i]["samples"]))
        typical = min(ix, key=lambda i: (abs(events[i]["severity"]-level),
                                        abs(events[i]["samples"]-length), i == worst))
        result[code] = {"worst": worst, "typical": typical}
    return result


def totals(rows):
    all_flags = np.concatenate([r["flags"] for r in rows.values()])
    count = Counter(all_flags.tolist())
    result = dict(samples=len(all_flags), by_code=dict(sorted(count.items())))
    for key, mask in (("bend", 4), ("cross", 3), ("either", 7)):
        cases = set()
        runs = 0
        for (name, _), row in rows.items():
            present = (row["flags"] & mask) != 0
            if present.any():
                cases.add(name)
            runs += len(intervals(present, row["loop"]))
        result[key] = dict(samples=int(np.count_nonzero(all_flags & mask)), episodes=runs, clips=sorted(cases))
    return result


def text_report(rows, events, picks):
    t = totals(rows)
    def line(i):
        e = events[i]
        value = "пар " + str(e["severity"]) if e["code"] & 3 else f"{e['severity']:.2f}°"
        return f"{e['clip']} {e['side']} {e['k']/4:g} ({value})"
    res = [f"{VERSION} · 33 клипа × L/R · 6 725 поз · 240 Гц · {t['samples']} отсчётов лап",
           f"Сгиб {t['bend']['samples']}, пересечение {t['cross']['samples']}, "
           f"всего с признаками {t['either']['samples']}, без них {t['by_code'][0]}.",
           "Проверены обе передние лапы, поверхность 43–317 мм в покое. Пропущенных клипов нет.",
           "Показаны пик и обычный пример. Пары треугольников не измеряют глубину."]
    for code, choice in picks.items():
        size = sum(e["code"] == code for e in events)
        res.append(f"{code} · {LABELS[code]} · {size} эп. / {t['by_code'][code]} отсч. · "
                   f"{line(choice['worst'])} / {line(choice['typical'])}")
    score, name, s, k = max((float(row["score"][k]), name, s, int(k))
                            for (name, s), row in rows.items() for k in np.flatnonzero(row["flags"] & 4))
    res.extend([f"Максимум сгиба по фильтру · {name} {s} {k/4:g} ({score:.2f}°).",
                "Контроль без обоих признаков · alert R 25.",
                "Кадры 60 Гц, шаг 0.25, границы включены. Начало > конца означает переход через стык.",
                "Вне интервалов оба признака отсутствуют. Все интервалы (клип, лапа, код, начало, конец)"])
    for e in events:
        res.append(f"{e['clip']} {e['side']} {e['code']} {e['a']/4:g} {e['b']/4:g}")
    return "\n".join(res)+"\n"


def expand(text, lengths, loops):
    """Decode only printed intervals, without a survey, a mask or example metadata."""
    parsed = {key: [0]*n for key, n in lengths.items()}
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if "Все интервалы (" in line)
    for line in lines[start+1:]:
        name, s, label, left, right = line.split()
        cells = parsed[name, s]
        a, b = float(left)*4, float(right)*4
        check(label in ("1", "2", "4", "5", "6") and a.is_integer() and b.is_integer() and
              0 <= a < len(cells) and 0 <= b < len(cells), "Invalid interval")
        check(a <= b or name in loops, "Invalid seam")
        for k in range(len(cells)):
            inside = (a <= k <= b) if a <= b else (k >= a or k <= b)
            if inside:
                check(cells[k] == 0, "Overlapping intervals")
                cells[k] = int(label)
    return parsed


def verify(text, data):
    # Independent reference: exact archived runs and individual cross records.
    lengths = {(name, s): n for name, (_, n) in data.clips.items() for s in "LR"}
    loops = {name for name, clip in data.book["clips"].items() if clip["loop"]}
    got = expand(text, lengths, loops)
    for (name, s), cells in got.items():
        expected = [0]*len(cells)
        for a, b in data.survey[name][s]["after"]["double"]["60"]:
            for k in range(round(4*a), round(4*b)+1):
                expected[k] = 4
        for f, _, x, y in data.cross["Hound02"][name][s]:
            zone = 1 if any(data.vertices[i, 1] < .1185 for i in x+y) else 2
            expected[round(4*f)] |= zone
        check(cells == expected, f"Coverage mismatch {name} {s}")
    return sum(map(len, got.values()))


def sampling(events, rows):
    """Count episodes and clips wholly missed by a sparser fixed time grid."""
    result = {}
    for step in (1, 2, 4, 8):
        trials = []
        for phase in range(step):
            lost = [i for i, e in enumerate(events) if not any(k % step == phase for k in
                    ticks(e["a"], e["b"], len(rows[e["clip"], e["side"]]["flags"])))]
            present = {e["clip"] for i, e in enumerate(events) if i not in lost}
            trials.append(dict(phase=phase, missed=lost,
                               missed_clips=sorted({e["clip"] for e in events}-present)))
        result[str(240//step)] = trials
    return result


def json_line(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))+"\n"


def records(rows):
    for (name, s), r in rows.items():
        for k, code in enumerate(r["flags"]):
            yield [name, s, k/4, int(code), int(r["stance"][k]), round(float(r["drift"][k]), 4),
                   round(float(r["back"][k]), 4), round(float(r["score"][k]), 4),
                   int(r["count"][k]), *[round(float(x), 4) for x in r["angle"][k]]]
