"""Local read-only analysis of Anna C1 reports. Writes only derived review files."""

import argparse
import difflib
import hashlib
import json
import os
import re
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REPORTS = Path("polyana/anna/c1")
PACKAGES = Path("polyana/codex-skills/packages")
OUT = Path("outputs/anna-experience")
CAPTURE = "unreal-editor-automation/references/capture.md"
TARGETS = {
    "съёмка": CAPTURE,
    "передача": "project-handoff/SKILL.md",
    "эксперимент": "character-experiment/references/compare.md",
    "морф": "metahuman-development/references/traits.md",
    "перенос": "blender-unreal-pipeline/references/transfer.md",
    "оценка": "character-visual-qa/references/motion.md",
    "аудит": "skill-quality-audit/references/behavior.md",
}
LEGACY = json.loads(Path(__file__).with_name("legacy.json").read_text(encoding="utf-8"))
MAX = 512 * 1024


def digest(b):
    return hashlib.sha256(b).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def safe(root, rel):
    path = root / rel
    if path.resolve() != path or not path.is_relative_to(root) or ".." in path.parts:
        raise ValueError("Путь вне области обработки или ссылка")
    return path


def read(path):
    if not path.is_file() or path.stat().st_size > MAX:
        raise ValueError("Нет документа или превышен лимит")
    data = path.read_bytes()
    if len(data) > MAX:
        raise ValueError("Превышен лимит")
    return data


def write_once_changed(path, data):
    if path.exists() and path.read_bytes() == data:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    try:
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)


@contextmanager
def lock(path):
    # The OS releases the lock even after an interrupted process.
    with path.open("a+b") as f:
        if os.name == "nt":
            import msvcrt

            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(f, fcntl.LOCK_EX)
        yield


def clean(s):
    if (
        not 2 <= len(s) <= 460
        or any(x in s for x in ("<", ">", "`", "://", "\\", "]:", "]("))
        or not s.isprintable()
        or re.search(r"(?i)(password|пароль|secret|api.key|bearer |token=|sk-[a-z0-9]{12})", s)
    ):
        raise ValueError("Недопустимый текст")
    return s


def blocks(lines):
    start = None
    for i, line in enumerate(lines + ["## end"]):
        if line.startswith("#"):
            if start is not None:
                yield start + 1, lines[start + 1 : i]
            start = i if line.strip() == "## Разбор опыта" else None


def parse(lines):
    fields = {}
    required = ("Опыт", "Сбой", "Исправление", "Проверка", "Источник")
    for line in lines:
        if not line.strip():
            continue
        key, sep, val = line.partition(":")
        if not sep or key not in (*required, "Тема", "Правило") or key in fields:
            raise ValueError("Неверные поля")
        fields[key] = clean(val.strip())
    if not all(k in fields for k in required):
        raise ValueError("Неполная запись")
    topic, rule = fields.get("Тема", ""), fields.get("Правило", "")
    if (topic and topic not in TARGETS) or bool(topic) != bool(rule):
        raise ValueError("Нужны тема и правило вместе")
    if len(rule) and len(rule) < 30:
        raise ValueError("Короткое правило")
    if not re.fullmatch(r"[\w.-]{2,64}", fields["Опыт"]):
        raise ValueError("Неверный ID")
    if re.search(
        r"не проверен|нет провер|не подтверж|не удалось|не решен|не решён|на паузе|не запуск|ожидает|не проверял",
        fields["Проверка"].lower(),
    ):
        raise ValueError("Нет контрольного результата")
    return (*(fields[k] for k in required[:4]), topic, rule), fields["Источник"]


def extract(root):
    records, warnings, docs = [], [], {}
    for folder in (REPORTS, OUT / "inbox"):
        for p in sorted(safe(root, folder).glob("*.md")):
            rel = p.relative_to(root).as_posix()
            try:
                if not re.fullmatch(r"[\w. -]+\.md", p.name):
                    raise ValueError("Имя файла")
                data = read(safe(root, rel))
                docs[rel] = (digest(data), data.decode("utf-8-sig").splitlines())
            except (OSError, ValueError):
                warnings.append("Не прочитан документ " + digest(rel.encode())[:10])
    for missing in sorted({s["source"].rsplit(":", 1)[0] for s in LEGACY} - docs.keys()):
        warnings.append("Нет исходного отчёта " + missing)
    for rel, (sha, lines) in docs.items():
        for seed in LEGACY:
            source, pos = seed["source"].rsplit(":", 1)
            if source != rel:
                continue
            n = int(pos)
            if (
                n > len(lines)
                or digest(" ".join(lines[n - 1].casefold().split()).encode()) != seed["quote_hash"]
            ):
                warnings.append("Перепроверить старое наблюдение " + seed["source"])
                continue
            records.append(dict(seed, report=seed["source"], report_hash=sha, source_hash=sha))
        for n, block in blocks(lines):
            try:
                lesson, location = parse(block)
                location, _, expected = location.partition("#")
                filename, sep, index = location.rpartition(":")
                if (
                    not sep
                    or not re.fullmatch(r"[\w.-]+\.md", filename)
                    or not re.fullmatch("[1-9][0-9]{0,5}", index)
                ):
                    raise ValueError("Ссылка")
                src = (REPORTS / filename).as_posix()
                refsha, content = docs[src]
                if expected != refsha and (src != rel or expected):
                    raise ValueError("Источник изменился")
                pos = int(index)
                quote = content[pos - 1].strip()
                if (
                    len(quote) < 15
                    or quote.startswith("#")
                    or (src == rel and n <= pos <= n + len(block))
                ):
                    raise ValueError("Нужен первичный результат")
                records.append(make(lesson, rel, n, sha, src, pos, refsha, quote))
            except (ValueError, KeyError, IndexError):
                warnings.append(f"Неполная запись или неверный источник {rel}:{n}")
    unique = {}
    for row in records:
        key = (row["run"].casefold(), row["source"], row["quote_hash"])
        if key in unique and unique[key]["fix"] != row["fix"]:
            warnings.append("Различаются записи одного опыта " + row["source"])
            unique[key]["rule"] = ""
        else:
            unique.setdefault(key, row)
    return list(unique.values()), warnings


def make(lesson, rel, n, sha, src, pos, refsha, quote):
    run, problem, fix, check, topic, rule = lesson
    return {
        "run": run,
        "problem": problem,
        "fix": fix,
        "check": check,
        "topic": topic,
        "rule": rule,
        "report": f"{rel}:{n}",
        "report_hash": sha,
        "source": f"{src}:{pos}",
        "source_hash": refsha,
        "quote_hash": digest(" ".join(quote.casefold().split()).encode()),
    }


def draft(root, records):
    groups = {}
    for row in records:
        if row["rule"]:
            groups.setdefault((row["topic"], row["rule"]), []).append(row)
    for (topic, rule), rows in sorted(groups.items()):
        # Require separate experiments, documents and source passages.
        if not any(
            all(a[k].casefold() != b[k].casefold() for k in ("run", "source_hash", "quote_hash"))
            for i, a in enumerate(rows)
            for b in rows[:i]
        ):
            continue
        rel = (PACKAGES / TARGETS[topic]).as_posix()
        data = read(safe(root, rel))
        old = data.decode("utf-8-sig").replace("\r\n", "\n")
        if " ".join(rule.casefold().split()) in " ".join(old.casefold().split()):
            continue
        new = old.rstrip("\n") + "\n\n" + rule + "\n"
        patch = "".join(
            difflib.unified_diff(old.splitlines(True), new.splitlines(True), "a/" + rel, "b/" + rel)
        )
        result = {
            "path": rel,
            "base": digest(data),
            "rule": rule,
            "diff": patch,
            "evidence": sorted({r["source"] for r in rows}),
            "inputs": digest(encode(rows)),
        }
        result["id"] = digest(encode(result))
        yield result


def judge(pairs):
    """Human labels only. Passing means eligible for review, never for applying."""
    if not isinstance(pairs, list) or len(pairs) < 8:
        return "недостаточно данных"
    seen = set()
    improvements = 0
    for p in pairs:
        if not isinstance(p, dict) or not isinstance(p.get("case"), str):
            return "неполные пары"
        case = p["case"].strip().casefold()
        if (
            not case
            or case in seen
            or any(type(p.get(k)) is not bool for k in ("A", "B", "critical"))
        ):
            return "неполные пары"
        seen.add(case)
        if p["critical"] or (p["A"] and not p["B"]):
            return "отклонено"
        improvements += int(p["B"] and not p["A"])
    return "на рассмотрение" if improvements >= 2 else "нет доказанного выигрыша"


def assess(root, item):
    folder = OUT / "trials" / item["id"]
    path = safe(root, folder / "pairs.json")
    if not path.exists():
        return "ожидает парной проверки", None
    try:
        test = json.loads(read(path).decode("utf-8-sig"))
        if test["id"] != item["id"] or test["base"] != item["base"]:
            raise ValueError()
        if not isinstance(test["pairs"], list):
            raise TypeError()
        hashes = set()
        for pair in test["pairs"]:
            key = pair["case"]
            if not isinstance(key, str) or not re.fullmatch(r"[a-z0-9_-]{1,48}", key):
                raise ValueError()
            for arm in ("A", "B"):
                raw = read(safe(root, folder / (key + "-" + arm + ".txt")))
                if not raw.strip() or digest(raw) != pair["sha" + arm]:
                    raise ValueError()
                hashes.add(digest(raw))
        if len(hashes) < 8:
            raise ValueError()
        return judge(test["pairs"]), digest(encode(test))
    except (ValueError, TypeError, KeyError, OSError):
        return "проверьте протокол и свидетельства", None


def build(root):
    records, warnings = extract(root)
    proposals = []
    for item in draft(root, records):
        item["status"], item["assessment"] = assess(root, item)
        proposals.append(item)
    return {"records": records, "warnings": warnings, "proposals": proposals}


def markdown(data):
    lines = [
        "# Анна C1 · разбор технических опытов",
        "",
        "Локальные наблюдения по отчётам. Перед использованием сверить область действия и свежие указания автора.",
        "Текст предложений предназначен для оценки. Установка отключена.",
        "",
        f"Записей {len(data['records'])} · предложений {len(data['proposals'])} · предупреждений {len(data['warnings'])}",
        "",
        *data["warnings"],
        "",
        "## Очередь предложений",
        "",
    ]
    if not data["proposals"]:
        lines += ["Нет предложений с двумя разными источниками.", ""]
    for p in data["proposals"]:
        lines += [
            f"### {p['status'].capitalize()} · {Path(p['path']).name}",
            "",
            "Предлагаемый текст",
            "",
            "> " + p["rule"],
            "",
            "Основания — " + ", ".join(p["evidence"]),
            "",
            f"Файл `{p['path']}`  ",
            f"SHA-256 основы `{p['base']}`  ",
            f"Номер проверки `{p['id']}`",
            "",
        ]
    lines += ["## Журнал опыта", ""]
    for r in data["records"]:
        path, num = r["source"].rsplit(":", 1)
        lines += [
            f"### {r['run']} · {r['problem']}",
            "",
            r["fix"],
            "",
            r["check"],
            "",
            f"[{Path(path).name}, строка {num}](../../{path.replace(' ', '%20')}#L{num})",
            "",
        ]
    return "\n".join(lines).encode()


def scan(root):
    out = safe(root, OUT)
    out.mkdir(parents=True, exist_ok=True)
    with lock(safe(root, OUT / ".lock")):
        data = build(root)
        raw = encode(data)
        version = digest(raw)
        folder = OUT / "history" / version
        safe(root, folder).mkdir(parents=True, exist_ok=True)
        for p in data["proposals"]:
            write_once_changed(safe(root, folder / (p["id"] + ".diff")), p["diff"].encode())
        write_once_changed(safe(root, folder / "review.json"), raw)
        write_once_changed(safe(root, OUT / "review.json"), raw)
        write_once_changed(safe(root, OUT / "REVIEW.md"), markdown(data))
        return version, data


def stop(root, event):
    if (
        event.get("hook_event_name") != "Stop"
        or event.get("stop_hook_active")
        or event.get("agent_id")
        or not event.get("cwd")
        or not Path(event["cwd"]).resolve().is_relative_to(root)
    ):
        return
    # No transcript, user text or assistant output is used or retained.
    if not safe(root, REPORTS).is_dir():
        return
    latest = safe(root, OUT / "review.json")
    page = safe(root, OUT / "REVIEW.md")
    if latest.exists() and page.exists():
        current = build(root)
        if latest.read_bytes() == encode(current) and page.read_bytes() == markdown(current):
            return
    scan(root)


def record(root, text):
    # A scoped assistant submits only a short event with a primary result.
    body = text.strip().splitlines()
    lesson, anchor = parse(body)
    filename, _, index = anchor.rpartition(":")
    if not re.fullmatch(r"[\w.-]+\.md", filename) or not re.fullmatch("[1-9][0-9]{0,5}", index):
        raise ValueError("Нужен источник ИМЯ.md:строка из c1")
    src = safe(root, REPORTS / filename)
    raw = read(src)
    lines = raw.decode("utf-8-sig").splitlines()
    if (
        int(index) > len(lines)
        or len(lines[int(index) - 1].strip()) < 15
        or lines[int(index) - 1].strip().startswith("#")
    ):
        raise ValueError("Нужна строка с результатом")
    clean_lines = [s for s in body if not s.startswith("Источник:")]
    clean_lines.append("Источник: " + anchor + "#" + digest(raw))
    report = ("## Разбор опыта\n\n" + "\n".join(clean_lines) + "\n").encode()
    safe(root, OUT / "inbox").mkdir(parents=True, exist_ok=True)
    path = safe(root, OUT / "inbox" / (digest(report) + ".md"))
    with lock(safe(root, OUT / ".lock")):
        # A renamed run citing the same proof is not a second observation.
        fields = ("problem", "fix", "check", "topic", "rule")
        previous, _ = extract(root)
        if not any(
            row["source"] == (REPORTS / filename).as_posix() + ":" + index
            and row["source_hash"] == digest(raw)
            and tuple(row[k] for k in fields) == tuple(lesson[1:])
            for row in previous
        ):
            write_once_changed(path, report)
    return scan(root)


def main():
    parser = argparse.ArgumentParser(description="Сверка отчётов Анны C1")
    parser.add_argument("mode", choices=["scan", "preview", "stop", "check", "record"])
    mode = parser.parse_args().mode
    if mode == "stop":
        try:
            event = json.loads(sys.stdin.buffer.read(2 * 1024 * 1024 + 1).decode("utf-8-sig"))
            stop(ROOT, event)
        except (ValueError, OSError, TypeError, AttributeError, KeyError, RuntimeError):
            print(
                json.dumps(
                    {"systemMessage": "Сверка отчётов Анны не завершена. Проверьте learn.py check."}
                )
            )
        else:
            print("{}")
        return 0
    if mode == "preview":
        print(markdown(build(ROOT)).decode())
        return 0
    if mode == "check":
        data = build(ROOT)
        raw = encode(data)
        if safe(ROOT, OUT / "review.json").read_bytes() != raw or safe(
            ROOT, OUT / "REVIEW.md"
        ).read_bytes() != markdown(data):
            print("Отчёт устарел. Повторите scan.")
            return 3
        print("Содержимое соответствует текущим источникам.")
    else:
        if mode == "record":
            raw = sys.stdin.buffer.read(16385)
            if len(raw) > 16384:
                raise ValueError("Слишком длинная запись")
            version, data = record(ROOT, raw.decode("utf-8-sig"))
        else:
            version, data = scan(ROOT)
        print(OUT / "REVIEW.md", OUT / "history" / version)
    for proposal in data["proposals"]:
        print(proposal["status"], proposal["path"])
    for message in data["warnings"]:
        print(message)
    return 1 if data["warnings"] else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as exc:
        print(f"Разбор остановлен. {exc}", file=sys.stderr)
        sys.exit(2)
