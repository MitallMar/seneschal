"""One-way, explicit deployment of committed Seneschal skills. No network."""

import argparse
import hashlib
import json
import os
import posixpath
import re
import stat
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREFIX = Path("polyana/codex-skills/packages")
INSTALLED = Path.home() / ".codex/skills"
BACKUPS = Path.home() / ".codex/skill-backups/seneshal"
sys.path.insert(0, str(HERE / "experience"))
from learn import lock

TEXT = {
    ".md",
    ".py",
    ".yaml",
    ".yml",
    ".json",
    ".html",
    ".txt",
    ".js",
    ".cjs",
    ".mjs",
    ".gd",
    ".css",
    ".csv",
    ".toml",
    ".ps1",
    ".svg",
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, timeout=60
    ).stdout


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def content(name, raw):
    return raw.replace(b"\r\n", b"\n") if Path(name).suffix.lower() in TEXT else raw


def path(base, rel):
    parts = rel.split("/")
    require(
        all(
            p not in ("", ".", "..")
            and not p.endswith((" ", "."))
            and not re.search(r"[\\:\x00-\x1f]", p)
            for p in parts
        ),
        "Неверный путь",
    )
    target = base.joinpath(*parts)
    require(
        target.resolve() == target and target.is_relative_to(base),
        "Ссылка или выход за пределы пакета " + rel,
    )
    for check in [base, *[p for p in target.parents if p.is_relative_to(base)], target]:
        if check.exists():
            st = check.lstat()
            require(
                not check.is_symlink()
                and not getattr(st, "st_file_attributes", 0) & 1024,
                "Ссылка " + rel,
            )
            if check == target:
                require(
                    stat.S_ISREG(st.st_mode) and st.st_nlink == 1,
                    "Требуется обычный файл " + rel,
                )
            else:
                require(stat.S_ISDIR(st.st_mode), "Конфликт каталога " + rel)
    return target


def files(root, rev):
    result = {}
    for entry in git(root, "ls-tree", "-rz", rev, "--", PREFIX.as_posix()).split(b"\0"):
        if not entry:
            continue
        info, raw = entry.split(b"\t", 1)
        mode, kind, oid = info.decode().split()
        rel = Path(raw.decode("utf-8")).relative_to(PREFIX).as_posix()
        require(
            kind == "blob"
            and mode in ("100644", "100755")
            and re.match(r"^[a-z0-9][a-z0-9-]*/", rel),
            "Неподдерживаемый объект " + rel,
        )
        require(rel.casefold() not in result, "Конфликт регистра " + rel)
        result[rel.casefold()] = (rel, oid)
    out = dict(result.values())
    require(
        out and all(k.split("/")[0] + "/SKILL.md" in out for k in out),
        "Неполные пакеты",
    )
    return out


def read_tree(base, packages):
    result = {}
    for name in sorted(packages):
        top = base / name
        require(
            top.resolve() == top and not top.is_symlink(), "Ссылка на пакет " + name
        )
        if not top.exists():
            continue
        require(top.is_dir(), "Ожидался каталог " + name)
        for f in top.rglob("*"):
            require(
                not f.is_symlink()
                and not getattr(f.lstat(), "st_file_attributes", 0) & 1024,
                "Ссылка в " + name,
            )
            if f.is_dir() or "__pycache__" in f.parts or f.suffix == ".pyc":
                continue
            rel = f.relative_to(base).as_posix()
            result[rel] = path(base, rel).read_bytes()
    return result


def old_version(root, rev, rel, value):
    name = (PREFIX / rel).as_posix()
    for commit in (
        git(root, "log", "--format=%H", "--diff-filter=AM", rev, "--", name)
        .decode()
        .splitlines()
    ):
        if content(rel, git(root, "show", commit + ":" + name)) == content(rel, value):
            return commit
    return None


def portable_links(tree):
    """Local Markdown targets must still exist when only the packages are copied."""
    for rel, data in tree.items():
        if not rel.endswith(".md"):
            continue
        for href in re.findall(r"\]\(([^)]+)\)", data.decode("utf-8-sig")):
            name = href.partition("#")[0]
            if not name or "://" in name:
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(rel), name))
            require(
                target in tree or any(k.startswith(target + "/") for k in tree),
                "Ссылка не переносится при установке " + rel + " → " + name,
            )


def assess(root, installed):
    rev = git(root, "rev-parse", "HEAD").decode().strip()
    tracked = files(root, rev)
    packages = {k.split("/")[0] for k in tracked}
    require(
        not git(
            root,
            "status",
            "--porcelain",
            "--untracked-files=all",
            "--",
            PREFIX.as_posix(),
        ),
        "В проектных пакетах есть незавершённые правки",
    )
    source = read_tree(root / PREFIX, packages)
    require(source.keys() == tracked.keys(), "Состав проекта отличается от HEAD")
    portable_links(source)
    local = read_tree(installed, packages)
    changes = []
    for rel in sorted(tracked.keys() | local.keys()):
        previous = None
        if rel not in tracked:
            state = "extra"
        else:
            if rel not in local:
                state = "missing"
            elif content(rel, source[rel]) == content(rel, local[rel]):
                continue
            else:
                previous = old_version(root, rev, rel, local[rel])
                state = "outdated" if previous else "conflict"
            require(
                content(rel, source[rel])
                == content(rel, git(root, "cat-file", "blob", tracked[rel])),
                "Не совпадает с коммитом " + rel,
            )
        changes.append(
            {
                "file": rel,
                "state": state,
                "previous": previous,
                "before": sha(local[rel]) if rel in local else None,
                "after": sha(source[rel]) if rel in source else None,
            }
        )
    return {
        "revision": rev,
        "packages": len(packages),
        "files": len(tracked),
        "changes": changes,
    }


def assert_value(target, expected):
    require(
        (sha(target.read_bytes()) if target.exists() else None) == expected,
        "Изменение после сверки " + target.name,
    )


def atomic(target, raw, expected):
    target.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    tmp = Path(f.name)
    try:
        assert_value(target, expected)
        if expected is None:
            # Atomic create without replacing a concurrently added file.
            os.link(tmp, target)
        else:
            os.replace(tmp, target)
    finally:
        tmp.unlink(missing_ok=True)


def restore(root, installed, folder):
    plan = json.loads(path(folder, "manifest.json").read_bytes())
    require(re.fullmatch("[a-f0-9]{40,64}", plan["revision"]), "Коммит резервной копии")
    allowed = files(root, plan["revision"])
    actions = []
    for item in plan["changes"]:
        rel = item["file"]
        require(rel in allowed, "Чужой путь в резервной копии")
        target = path(installed, rel)
        current = sha(target.read_bytes()) if target.exists() else None
        if current == item["before"]:
            continue
        require(current == item["after"], "Локальная правка после установки " + rel)
        require(
            content(rel, target.read_bytes())
            == content(rel, git(root, "cat-file", "blob", allowed[rel])),
            "Файл не соответствует установке",
        )
        old = None
        if item["before"] is not None:
            backup = path(folder, "before/" + rel)
            assert_value(backup, item["before"])
            old = backup.read_bytes()
        actions.append((item, old))
    for item, old in reversed(actions):
        rel = item["file"]
        target = path(installed, rel)
        assert_value(target, item["after"])
        if old is None:
            saved = path(folder, "withdrawn/" + rel)
            saved.parent.mkdir(parents=True, exist_ok=True)
            require(not saved.exists(), "Конфликт в резервной копии")
            target.rename(saved)
        else:
            atomic(target, old, item["after"])
        assert_value(target, item["before"])
    for rel in sorted(plan["new_dirs"], key=lambda x: -len(x.split("/"))):
        require(any(k.startswith(rel + "/") for k in allowed), "Чужой каталог")
        directory = installed / rel
        require(
            directory.resolve() == directory and directory.is_relative_to(installed),
            "Ссылка при откате",
        )
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()
    return len(actions)


def apply(root, installed, backups, expected):
    plan = assess(root, installed)
    require(plan["revision"] == expected, "Сменился HEAD")
    require(
        all(i["state"] in ("missing", "outdated") for i in plan["changes"]),
        "Сначала разберите локальные отличия",
    )
    if not plan["changes"]:
        return None
    touched = {i["file"].split("/")[0] for i in plan["changes"]}
    old = read_tree(installed, touched)
    new = read_tree(root / PREFIX, touched)
    for item in plan["changes"]:
        rel = item["file"]
        require(
            sha(new[rel]) == item["after"]
            and (sha(old[rel]) if rel in old else None) == item["before"],
            "Изменение до копирования " + rel,
        )
    batch = (
        datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
    )
    folder = backups / batch
    require(folder.resolve() == folder, "Недоступный путь резерва")
    folder.mkdir(parents=True, exist_ok=False)
    plan["new_dirs"] = sorted(
        {
            p.relative_to(installed).as_posix()
            for k in new
            for p in (installed / k).parents
            if p != installed and p.is_relative_to(installed) and not p.exists()
        }
    )
    plan["backup"] = {rel: sha(raw) for rel, raw in old.items()}
    for rel, raw in old.items():
        dest = path(folder, "before/" + rel)
        atomic(dest, raw, None)
        assert_value(dest, sha(raw))
    atomic(
        path(folder, "manifest.json"),
        json.dumps(plan, ensure_ascii=False, indent=2).encode(),
        None,
    )
    require(
        read_tree(installed, touched) == old,
        "Установка изменилась за время резервирования",
    )
    try:
        for i in sorted(plan["changes"], key=lambda x: x["file"].endswith("/SKILL.md")):
            atomic(path(installed, i["file"]), new[i["file"]], i["before"])
        check = assess(root, installed)
        require(
            check["revision"] == expected and not check["changes"],
            "Итоговая проверка не прошла",
        )
    except BaseException:
        print("Сбой установки. Резерв " + batch, file=sys.stderr)
        restore(root, installed, folder)
        raise
    return batch


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="mode", required=True)
    sub.add_parser("check")
    sub.add_parser("apply").add_argument("revision")
    sub.add_parser("rollback").add_argument("batch")
    args = cli.parse_args()
    if args.mode == "check":
        plan = assess(ROOT, INSTALLED)
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return int(bool(plan["changes"]))
    require(BACKUPS.resolve() == BACKUPS, "Проверьте расположение резерва")
    BACKUPS.mkdir(exist_ok=True, parents=True)
    with lock(path(BACKUPS, ".lock")):
        if args.mode == "apply":
            print(apply(ROOT, INSTALLED, BACKUPS, args.revision) or "Изменений нет")
        else:
            require(
                re.fullmatch("[0-9]{8}T[0-9]{6}Z-[a-f0-9]{8}", args.batch),
                "Неверный ID",
            )
            print(
                "Восстановлено файлов", restore(ROOT, INSTALLED, BACKUPS / args.batch)
            )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        subprocess.SubprocessError,
    ) as err:
        sys.exit("Остановлено. " + str(err))
