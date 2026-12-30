"""Local blind predictions. A check is never run or skipped by this module."""

import argparse
import hashlib
import json
import re
import runpy
import sqlite3
import struct
import sys
import time
from collections import Counter
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE / "stats.py"))
ROOT = S["ROOT"]
require, token = S["require"], S["token"]
DAY = 86400
CONFIG = json.loads((HERE / "routes.json").read_bytes())


def choose(policy, facts, needs, inputs):
    """Match capabilities to individual goals. Unspecified facts cannot match."""
    needs, inputs = set(needs), set(inputs)
    require(needs and all(needs), "Нужна цель")
    candidates = [
        p
        for p in policy["profiles"]
        if all(v != "unknown" and facts.get(k) == v for k, v in p["when"].items())
    ]
    covered = set()
    for p in candidates:
        if set(p["requires"]) <= inputs:
            covered.update(needs.intersection(p["covers"]))
    remaining = needs - covered
    suggested = {}
    for p in policy["alternatives"]:
        if set(p["requires"]) <= inputs:
            for need in sorted(remaining.intersection(p["covers"])):
                suggested.setdefault(need, p["method"])
    gaps = remaining - suggested.keys()
    if covered:
        mode = "partial" if remaining else "full"
    else:
        mode = "unknown" if gaps else "skip"
    return {
        "use": mode,
        "covered": sorted(covered),
        "alternatives": suggested,
        "gaps": sorted(gaps),
    }


def motion_snapshot(name, facts, glb=None):
    """Match only the surveyed bundle, never a body name or a file name alone."""
    stage = runpy.run_path(str(ROOT / "polyana/ustye/motion01/stage.py"))
    folder = stage["inside"](stage["LAB"], Path("inputs") / stage["label"](name))
    body = facts.get("body")
    if glb:
        manifest = stage["js"](stage["inside"](folder, "manifest.json"))
        match = [k for k, v in manifest.items() if k.endswith(".glb") and v == glb]
        require(len(match) == 1, "Другая выгрузка")
        kind = match[0].split("/")[0]
        inferred = {"orc": "DI-0045@rig01", "dog": "DI-0001@v11"}[kind]
        require(body in (None, inferred), "Конфликт тела")
        body = inferred
    if body == "DI-0045@rig01":
        manifest = stage["verify"](folder, False)
        require(
            token(manifest)
            == "dc515aa77fd6f9ff9f3a0040c6b2eafc98e37d4c47a4b004900dead002c465df",
            "Версия Outfit01",
        )
        if glb:
            require(glb in manifest.values(), "Другая сетка")
            facts.setdefault("kit", "pass01")
            facts.setdefault("body", body)
        return "orc", token(manifest)
    require(body in ("DI-0001@v11", "MoCap04-F03"), "Иная версия тела")
    manifest = stage["verify"](folder, True)
    if glb:
        require(glb == manifest["dog/Hound.glb"], "Другая сетка")
        facts.setdefault("body", body)
    return ("dog" if body == "DI-0001@v11" else "crab"), token(manifest)


def inspect_glb(path):
    p = Path(path)
    require(p.suffix.lower() == ".glb" and p.is_file(), "Нужен файл GLB")
    with p.open("rb") as f:
        header = f.read(20)
        require(len(header) == 20, "Заголовок GLB")
        magic, version, size, length, kind = struct.unpack("<4sIII4s", header)
        require(
            magic == b"glTF"
            and version == 2
            and size == p.stat().st_size
            and kind == b"JSON"
            and 0 < length <= min(size - 20, 16 * 1024 * 1024),
            "Формат GLB",
        )
        doc = json.loads(f.read(length))
        require(isinstance(doc, dict) and doc.get("meshes"), "Нет сеток")
        f.seek(0)
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    clips = {a.get("name") for a in doc.get("animations", []) if a.get("channels")}
    return (
        digest,
        clips,
        {
            "skins": len(doc.get("skins", [])),
            "clips": len(clips),
            "morph": any(
                p.get("targets") for m in doc["meshes"] for p in m.get("primitives", [])
            ),
        },
    )


def passport(domain, args, snapshot=None, glb=None):
    policy = CONFIG[domain]
    facts = {}
    for entry in args:
        key, sep, value = entry.partition("=")
        require(
            sep
            and key not in facts
            and re.fullmatch(r"[a-z][a-z0-9_]{0,30}", key)
            and re.fullmatch(r"[a-zA-Z0-9_.@,-]{1,120}", value),
            "Нужны короткие признаки без путей",
        )
        facts[key] = value
    needs = set(facts.pop("need", "").split(","))
    inputs = set(filter(None, facts.pop("have", "").split(",")))
    allowed = {
        v for p in policy["alternatives"] + policy["profiles"] for v in p["requires"]
    }
    reserved = set(policy.get("verified_only", []))
    require(
        inputs <= allowed and not inputs & reserved,
        "Неизвестный вход или неподтверждённый снимок",
    )
    require(
        facts.keys()
        <= {k for p in policy["profiles"] for k in p["when"]}
        | set(policy.get("context", [])),
        "Неизвестное поле",
    )
    bundle = asset = None
    features = {}
    if glb:
        require(domain == "motion", "Неизвестный формат")
        asset, clips, features = inspect_glb(glb)
        inputs.discard("mesh")
        if facts.get("clip") in clips:
            inputs.add("mesh")
        snapshot = snapshot or "pilot01"
    if snapshot:
        require(domain == "motion", "Нет адаптера снимка")
        try:
            require(not ({"gear","rig"} & facts.keys()),"Внешняя привязка требует сверки")
            verified, bundle = motion_snapshot(snapshot, facts, asset)
            inputs.add(verified)
        except (ValueError, TypeError, OSError, KeyError, RuntimeError):
            bundle = "unverified"
    return {
        "facts": facts,
        "need": sorted(needs),
        "have": sorted(inputs),
        "bundle": bundle,
        "asset": asset,
        "features": features,
    }


def predict(domain, data):
    policy = CONFIG[domain]
    return dict(
        version=policy["revision"],
        policy=token(policy),
        input=token(data),
        passport=data,
        **choose(policy, data["facts"], data["need"], data["have"]),
    )


def location():
    folder = S["journal"]()
    require(folder is not None, "Учёт отключён")
    db = folder.parent / ("router-" + folder.name + ".sqlite3")
    require(db.resolve() == db, "Ссылка на журнал")
    return db


def case_key(domain, case):
    require(domain in CONFIG and S["safe_id"](case), "Нужна область и короткий ID")
    return token([domain, case.casefold()])


def begin(domain, case, data):
    key = case_key(domain, case)
    pred = predict(domain, data)
    db = location()
    db.parent.mkdir(exist_ok=True, parents=True)
    with closing(sqlite3.connect(db)) as con, con:
        con.execute("""CREATE TABLE IF NOT EXISTS trials(
            id TEXT PRIMARY KEY, domain TEXT, started INTEGER, prediction TEXT,
            closed INTEGER, actual TEXT, proof TEXT UNIQUE)""")
        con.execute(
            "INSERT OR IGNORE INTO trials(id,domain,started,prediction) VALUES(?,?,?,?)",
            (key, domain, time.time_ns(), json.dumps(pred, sort_keys=True)),
        )
        stored = con.execute(
            "SELECT prediction FROM trials WHERE id=?", (key,)
        ).fetchone()
        require(
            json.loads(stored[0]) == pred,
            "ID занят другой версией. Исходная запись сохранена.",
        )


def finish(domain, case, ref, use, method, result, reason="other", optional=False):
    key = case_key(domain, case)
    db = location()
    if not db.is_file() and optional:
        return
    require(db.is_file(), "Нет предварительной записи")
    require(
        use in ("full", "partial", "skip")
        and result in ("checked", "limited")
        and (method == "native" if use == "full" else method in S["METHODS"])
        and reason in S["REASONS"]
        and (method != "none" or result == "limited"),
        "Неверный исход",
    )
    with closing(sqlite3.connect(db)) as con, con:
        row = con.execute(
            "SELECT started,actual FROM trials WHERE id=?", (key,)
        ).fetchone()
        if not row and optional:
            return
        require(row is not None, "Нет предварительной записи")
        name, _, line = ref.rpartition(":")
        lines = S["evidence"](name)
        require(line.isdigit() and 0 < int(line) <= len(lines), "Нет строки")
        quote = lines[int(line) - 1]
        require(quote and lines.count(quote) == 1, "Нет уникального свидетельства")
        actual = json.dumps(
            {
                "source": name,
                "quote": quote,
                "use": use,
                "method": method,
                "result": result,
                "reason": reason,
            }
        )
        if row[1]:
            require(row[1] == actual, "Уже закрыто другим свидетельством")
            return
        require((ROOT / name).stat().st_mtime_ns >= row[0], "Отчёт старше прогноза")
        now = time.time_ns()
        require(now > row[0], "Время до начала")
        changed = con.execute(
            "UPDATE OR IGNORE trials SET closed=?,actual=?,proof=? WHERE id=? AND actual IS NULL",
            (now, actual, token([domain, quote]), key),
        ).rowcount
        require(changed, "Это доказательство уже учтено")


def weekly(now=None):
    now = time.time_ns() if now is None else now
    db = location()
    if not db.exists():
        return {}
    con = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)
    try:
        rows = con.execute(
            "SELECT domain,started,prediction,closed,actual,proof FROM trials"
        ).fetchall()
    finally:
        con.close()
    report = {}
    lessons = {}
    for domain, started, raw, closed, actual, proof in rows:
        try:
            pred = json.loads(raw)
            require(token(pred["passport"]) == pred["input"], "Повреждён паспорт")
            version = domain + "/v" + str(pred["version"]) + "/" + pred["policy"][:8]
            group = report.setdefault(
                version,
                {"pending": 0, "week": Counter(), "previous": Counter(), "sources": []},
            )
            if not closed:
                group["pending"] += 1
                continue
            age = now - closed
            if age >= 14 * DAY * 10**9:
                continue
            period = "week" if age < 7 * DAY * 10**9 else "previous"
            counter = group[period]
            fact = json.loads(actual)
            require(
                started < closed <= now and token([domain, fact["quote"]]) == proof,
                "Порядок",
            )
            lines = S["evidence"](fact["source"])
            if lines.count(fact["quote"]) != 1:
                counter["stale"] += 1
                continue
            counter["paired"] += 1
            counter[fact["result"]] += 1
            counter["actual/" + fact["use"]] += 1
            if pred["gaps"]:
                counter["uncovered"] += 1
            if (
                fact["use"] != "full"
                and fact["result"] == "checked"
                and fact["method"] != "none"
            ):
                for need in pred["passport"]["need"]:
                    if len(pred["passport"]["need"]) == 1:
                        reason = "/".join([need, fact["reason"], fact["method"]])
                        lessons.setdefault((version, period, reason), set()).add(
                            fact["source"]
                        )
            if period == "week" and len(group["sources"]) < 4:
                group["sources"].append(
                    fact["source"] + ":" + str(lines.index(fact["quote"]) + 1)
                )
            if pred["use"] == "unknown":
                counter["abstained"] += 1
                continue
            counter["decided"] += 1
            same = pred["use"] == fact["use"]
            counter["agree" if same else "disagree"] += 1
            if pred["use"] == "full" and not same:
                counter["excess_full"] += 1
            if (
                same
                and fact["use"] != "full"
                and fact["method"] != "none"
                and not pred["gaps"]
                and len(set(pred["alternatives"].values())) == 1
            ):
                counter["method_compared"] += 1
                if fact["method"] in pred["alternatives"].values():
                    counter["method_match"] += 1
            if not same:
                counter["reason/" + fact["reason"]] += 1
        except (OSError, ValueError, TypeError, KeyError, IndexError):
            report["invalid"] = report.get("invalid", 0) + 1
    for (version, period, reason), sources in lessons.items():
        if len(sources) >= 2:
            report[version][period]["review/" + reason] = len(sources)
    return report


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    for act in ("begin", "finish"):
        p = sub.add_parser(act)
        p.add_argument("domain", choices=CONFIG)
        p.add_argument("case")
        if act == "begin":
            p.add_argument("facts", nargs="+")
            p.add_argument("--snapshot")
            p.add_argument("--glb")
        else:
            for field in ("ref", "use", "method", "result"):
                p.add_argument(field)
            p.add_argument("--reason", default="other")
    sub.add_parser("weekly")
    args = parser.parse_args()
    if args.action == "begin":
        begin(
            args.domain,
            args.case,
            passport(args.domain, args.facts, args.snapshot, args.glb),
        )
        print("Прогноз зафиксирован. Выберите проверку самостоятельно.")
    elif args.action == "finish":
        finish(
            args.domain,
            args.case,
            args.ref,
            args.use,
            args.method,
            args.result,
            args.reason,
        )
        print("Результат сохранён.")
    else:
        print(json.dumps(weekly(), ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
        sys.exit(str(exc))
