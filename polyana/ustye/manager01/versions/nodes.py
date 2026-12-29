"""Снять местную опись ComfyUI без загрузки узлов и без выхода в сеть."""
from pathlib import Path
import json
import os
import re
import subprocess
import sys
import tomllib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check


def git(folder, *args):
    return subprocess.check_output(["git", "-C", str(folder), *args], encoding="utf-8",
                                   stderr=subprocess.DEVNULL, timeout=8).strip()


def entry(folder):
    if (folder / ".git").is_dir():
        url = git(folder, "remote", "get-url", "origin")
        version = git(folder, "rev-parse", "--verify", "HEAD")
        channel = "HEAD"
    else:
        meta = tomllib.loads((folder / "pyproject.toml").read_text(encoding="utf-8-sig"))
        project = meta["project"]
        url = next(v for k, v in project["urls"].items() if k.casefold() in ("repository", "source"))
        channel = "node:" + project["name"]  # Реестр различает регистр в адресе.
        version = project["version"]
    match = re.fullmatch(r"https://github\.com/([a-zA-Z0-9._-]+/[a-zA-Z0-9._-]+)/?", url)
    check.require(match, "Нет подтверждённого открытого адреса GitHub")
    return [folder.name, match[1].removesuffix(".git"), channel, version, ""]


def collect(parent):
    rows, skipped = [], []
    for folder in sorted(parent.iterdir()):
        if not folder.is_dir() or folder.name.startswith(".") or folder.name == "__pycache__":
            continue
        try:
            check.require(not folder.is_symlink() and not folder.is_junction(), "Перенаправление")
            row = entry(folder)
            check.validate([row])
            rows.append(row)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration, subprocess.SubprocessError):
            skipped.append(folder.name)
    return check.validate(rows), skipped


if __name__ == "__main__":
    path = Path(os.environ["LOCALAPPDATA"]) / "Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/custom_nodes"
    rows, skipped = collect(path)
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    print("Вне описи, нужна отдельная сверка — " + ", ".join(skipped), file=sys.stderr)
