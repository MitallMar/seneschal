"""Разовое чтение публичных метаданных по проверенной описи. Без установки и расписания."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
import urllib.error
import urllib.request

CATALOG = Path(__file__).with_name("catalog.json")
sys.path.insert(0, str(CATALOG.resolve().parent))
import tool_paths

SEPARATE = {"anthropics/rattle", "qubitpage/rattle-windows", "azakhary/humanoit"}
IDENT = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,100}")
COMMIT = re.compile(r"[a-f0-9]{40}")
VERSION = re.compile(r"v?(\d+(?:\.\d+){1,4})(-stable|-beta)?", re.I)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def repo(url):
    m = re.fullmatch(r"https://github\.com/([\w.-]+/[\w.-]+)/?", url or "", re.I)
    return m[1].removesuffix(".git").casefold() if m else None


def validate(rows):
    seen = set()
    for name, project, channel, base, note in rows:
        parts = project.split("/")
        require(len(parts) == 2 and all(IDENT.fullmatch(s) for s in parts), "Проверьте источник")
        require(name and name.casefold() not in seen, "Повтор или нет имени")
        seen.add(name.casefold())
        if channel.startswith("node:"):
            require(IDENT.fullmatch(channel[5:]), "Неверный пакет")
        elif channel.startswith("weight:"):
            require(all(IDENT.fullmatch(x) for x in channel[7:].split("/"))
                    and re.fullmatch("[0-9a-f]{64}", base), "Неверная запись весов")
            continue
        else:
            require(channel in ("release", "HEAD", "5.9", "blender-addon"), "Неизвестный канал")
            if channel == "blender-addon":
                require(project == "ahujasid/blender-mcp", "Неизвестный модуль")
        if channel in ("HEAD", "5.9"):
            require(COMMIT.fullmatch(base), "Нужна полная ревизия")
        else:
            require(IDENT.fullmatch(base), "Неверная версия")
    return rows


def address(project, channel):
    if channel == "blender-addon":
        return "https://raw.githubusercontent.com/ahujasid/blender-mcp/main/addon.py"
    if channel.startswith("weight:"):
        return "https://huggingface.co/api/models/" + project + "?blobs=true"
    if channel.startswith("node:"):
        return "https://api.comfy.org/nodes/" + channel[5:]
    route = "releases/latest" if channel == "release" else "commits/" + channel
    return "https://api.github.com/repos/" + project + "/" + route


def compare(project, channel, base, info):
    if channel in ("HEAD", "5.9"):
        current = info.get("sha", "")
        require(COMMIT.fullmatch(current), "Нет ревизии")
        return current, "совпадает" if current == base else "другая ревизия"
    if channel.startswith("weight:"):
        require(info["id"].casefold() == project.casefold(), "Другое происхождение")
        names = [f for f in info["siblings"] if f["rfilename"] == channel[7:]]
        require(len(names) == 1, "Не найден файл")
        current = names[0]["lfs"]["sha256"]
        require(re.fullmatch("[0-9a-f]{64}", current), "Нет полной суммы")
        return current, "совпадает" if current == base else "файл изменился"
    if channel == "blender-addon":
        current = info["addon"]
    elif channel == "release":
        require(info.get("draft") is False and info.get("prerelease") is False, "Нет основного выпуска")
        current = info["tag_name"]
    else:
        require(info["id"].casefold() == channel[5:].casefold()
                and repo(info["repository"]) == project.casefold(), "Другое происхождение")
        current = info["latest_version"]["version"]
    require(IDENT.fullmatch(current), "Проверьте метку версии")
    if current == base:
        return current, "совпадает"
    new, old = map(VERSION.fullmatch, (current, base))
    if new and old and new[2] == old[2]:
        a, b = [tuple(map(int, x[1].split("."))) for x in (new, old)]
        if len(a) == len(b) or (project == "hybridindie/godot-mcp" and len(a) >= 3 and len(b) >= 3):
            if a == b:
                return current, "совпадает"
            if a > b:
                return current, "новее в исходниках" if channel == "blender-addon" else "есть новее"
    return current, "проверить метку"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url):
    client = urllib.request.build_opener(NoRedirect)
    request = urllib.request.Request(url, headers={"User-Agent": "Ustye-versions/1"})
    with client.open(request, timeout=12) as res:
        body = res.read(2_000_001)
        require(len(body) <= 2_000_000, "Ответ слишком велик")
        if url.startswith("https://raw.githubusercontent.com/"):
            m = re.search(rb'bl_info\s*=\s*\{[^}]*?"version":\s*\((\d+),\s*(\d+)\)', body)
            require(m, "Не найдена версия аддона")
            return {"addon": ".".join(x.decode() for x in m.groups())}
        return json.loads(body)


def check(rows, get=fetch):
    result, cache = [], {}
    for name, project, channel, base, _ in validate(rows):
        url = address(project, channel)
        row = dict(name=name, project=project, channel=channel, base=base, source=url)
        try:
            if url not in cache:
                cache[url] = get(url)
            current, status = compare(project, channel, base, cache[url])
            row.update(current=current, status=status)
        except urllib.error.HTTPError as ex:
            row.update(status="нет подтверждения", error="HTTP " + str(ex.code))
        except (OSError, KeyError, TypeError, ValueError, AttributeError) as ex:
            row.update(status="нет подтверждения", error=type(ex).__name__)
        result.append(row)
    return result


def project_rows(tools=None):
    """Keep the wider historical inventory intact. The launch registry owns active releases."""
    if tools is None:
        tools = tool_paths.validate(tool_paths.read(tool_paths.BOOK))
    rows = validate(json.loads(CATALOG.read_text(encoding="utf-8-sig")))
    rows = [r for r in rows if r[1] not in {
        "anomalyco/baku", "PCGEx/PCGExtendedToolkit", "PinWright/pinwright-ue",
        "kismetai-io/Kismet", "ahujasid/blender-mcp",
    }]
    require(tools.keys() <= {r[0] for r in rows if r[2] == "release"}, "Нет источника выпуска")
    for row in rows:
        if row[0] in tools:
            row[3] = ("v" if row[3].startswith("v") else "") + tools[row[0]]["current"]
    return validate(rows)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--catalog", type=Path, default=CATALOG)
    cli.add_argument("--online", action="store_true", help="Разово запросить метаданные открытых проектов")
    args = cli.parse_args()
    if args.catalog.resolve() == CATALOG.resolve():
        rows = project_rows()
        if args.online:
            rows = [r for r in rows if r[1] not in SEPARATE]
    else:
        rows = validate(json.loads(args.catalog.read_text(encoding="utf-8-sig")))
    if args.online:
        print(json.dumps(dict(at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                              entries=check(rows)), ensure_ascii=False, indent=2))
    else:
        print(f"Проверена опись, записей {len(rows)}. Сетевых запросов не было.")
