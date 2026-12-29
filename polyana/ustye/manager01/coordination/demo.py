"""Восемь остановок одной работы, два независимых выбора. Без сети и рабочих баз."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from coordination import relay, study
from receiver import protocol as p

PAGE = HERE / "index.html"
STEPS = ("Поручения", "Проба", "Выбор", "Сдача", "Переход", "Приём", "Старт", "Итог")


def _worker(db, job, verb, number=1, **args):
    return relay.apply(db, f"{job}-{verb}-{number}", job, job + "-lab", verb, **args)


def read_notice(db, job):
    change, = relay.inbox(db, job + "-lab")
    _worker(db, job, "see", rule=change["rule"], event=change["to"])


def start(db, job, number=1):
    _worker(db, job, "start", number, basis=relay.view(db, job)["current"])


def submit(db, job, number=1):
    run, proof = f"{job}-start-{number}", f"{job}-report-{number}"
    relay.witness(db, job + "-lab", proof, job, run, relay.view(db, job)["basis"])
    return _worker(db, job, "submit", number, run=run, proof=proof)


def review(db, job):
    state = relay.view(db, job)
    relay.apply(db, job + "-review", job, state["customer"], "review", run=state["results"][-1]["run"])


def frame(db):
    parent = study.parent(db)
    overview = relay.overview(db, study.PARENT)
    rows = {}
    for job, state in overview["orders"].items():
        event, = state["basis"].values()
        revision = db.execute("SELECT revision FROM events WHERE event_id=? AND status='applied'",
                              (event,)).fetchone()[0]
        rows[job] = {"state": state["state"], "basis": revision,
                     "notice": state["notice"], "old": state["old"],
                     "ready": state["ready"], "valid": state["valid"]}
    return {"owner": overview["customer"], "session": overview["session"],
            "rule": parent["decisions"][study.FIELD]["revision"], "rows": rows}


def play(*, replace, confirmed):
    with closing(study.issued()) as db:
        frames = [frame(db)]
        for job in study.ORDERS:
            _worker(db, job, "accept")
            start(db, job)
        study.rule(db, "mount/test", "На стенде пробуем скобу.", status="trial")
        frames.append(frame(db))
        if replace:
            study.rule(db, study.FIELD, "В походе крепим щит скобой.")
            read_notice(db, "fit")
        frames.append(frame(db))
        for job in study.ORDERS:
            submit(db, job)
        if replace:
            start(db, "fit", 2)
        frames.append(frame(db))
        study.handoff(db, "bench-b")
        frames.append(frame(db))
        if confirmed:
            receipt = study.take(db)
        frames.append(frame(db))
        if confirmed:
            relay.resume(db, study.PARENT, "bench-b", receipt["event_id"],
                         persistent=True, command="author-start")
        if replace:
            read_notice(db, "cost")
            start(db, "cost", 2)
            submit(db, "fit", 2)
        if confirmed:
            review(db, "paint")
        frames.append(frame(db))
        if replace:
            submit(db, "cost", 2)
        if confirmed:
            for job in ("fit", "cost"):
                review(db, job)
        frames.append(frame(db))
        return frames


def dataset():
    """Страница получает только состояния учебного примера, без адресов и текстов отчётов."""
    row_data, frames, paths = [], [], {}

    def index(table, item):
        if item not in table:
            table.append(item)
        return table.index(item)

    for replace in (False, True):
        for confirmed in (False, True):
            path = []
            for f in play(replace=replace, confirmed=confirmed):
                f["rows"] = {k: index(row_data, row) for k, row in f["rows"].items()}
                path.append(index(frames, f))
            paths[f"{int(replace)}{int(confirmed)}"] = path
    return {"steps": STEPS, "paths": paths, "frames": frames, "rows": row_data}


def check_page(update=False):
    data = dataset()
    raw = PAGE.read_text(encoding="utf-8")
    marker = '<script id="trace" type="application/json">'
    start = raw.index(marker) + len(marker)
    end = raw.index("</script>", start)
    trace = p.encode(data).replace("<", "\\u003c")
    if update:
        PAGE.write_text(raw[:start] + trace + raw[end:], encoding="utf-8", newline="\n")
    else:
        p.require(raw[start:end] == trace, "outdated_page")
    print(f'{len(data["paths"])} paths, {len(STEPS)} steps, {len(data["frames"])} distinct frames')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trial-only", action="store_true")
    parser.add_argument("--no-confirmation", action="store_true")
    parser.add_argument("--step", type=int, choices=range(1, len(STEPS) + 1), default=4)
    cmd = parser.add_mutually_exclusive_group()
    cmd.add_argument("--check-page", action="store_true")
    cmd.add_argument("--update-page", action="store_true")
    options = parser.parse_args()
    if options.check_page or options.update_page:
        check_page(options.update_page)
    else:
        f = play(replace=not options.trial_only, confirmed=not options.no_confirmation)[options.step - 1]
        print(json.dumps(f, indent=2))
