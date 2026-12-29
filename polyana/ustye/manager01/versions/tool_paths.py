"""Read the trusted project tool registry. Never install, run or search PATH."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
from typing import NamedTuple

BOOK = Path(__file__).with_name("tools.json")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result), "duplicate key")
    return result


def read(path):
    return json.loads(Path(path).read_text("utf-8-sig"), object_pairs_hook=unique)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def validate(book):
    require(isinstance(book, dict) and set(book) == {"schema", "tools"}
            and type(book["schema"]) is int and book["schema"] == 1, "unknown registry")
    tools = book["tools"]
    require(isinstance(tools, dict) and tools, "empty registry")
    names = set()
    for name, tool in tools.items():
        require(name.strip() and name.casefold() not in names, "ambiguous tool name")
        names.add(name.casefold())
        require(isinstance(tool, dict) and set(tool) == {"updates", "current", "previous", "pins", "versions"}
                and tool["updates"] in ("standalone", "manual"),
                "bad entry for " + name)
        versions = tool["versions"]
        require(isinstance(versions, dict) and versions and isinstance(tool["pins"], dict)
                and not ({"current", "previous"} & tool["pins"].keys()),
                "bad versions or pins")
        targets = [tool["current"], *tool["pins"].values()]
        if tool["previous"] is not None:
            require(tool["previous"] != tool["current"], "previous equals current")
            targets.append(tool["previous"])
        require(all(isinstance(v, str) and v in versions for v in targets), "unknown version")
        paths, hashes = set(), set()
        for v, record in versions.items():
            require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._+-]*", v)
                    and isinstance(record, dict) and set(record) == {"path", "sha256"}, "bad release")
            path, sha = record["path"], record["sha256"]
            require(isinstance(path, str) and all(
                re.fullmatch(r"[\w.-][\w .-]*", p) and not p.endswith((" ", "."))
                and not PureWindowsPath(p).is_reserved() for p in path.split("/")
            ), "unsafe relative tool path")
            require(isinstance(sha, str) and re.fullmatch("[0-9a-f]{64}", sha), "bad SHA-256")
            require(sha not in hashes and path.casefold() not in paths, "ambiguous release")
            paths.add(path.casefold())
            hashes.add(sha)
    return tools


def tool_root(root=None):
    if root is None:
        root = os.environ.get("USTYE_TOOLS_ROOT")
    if root is None:
        base = os.environ.get("LOCALAPPDATA")
        require(base, "set USTYE_TOOLS_ROOT")
        config = Path(base) / "Seneschal/tools-root.txt"
        require(config.is_file(), "set USTYE_TOOLS_ROOT or create " + str(config))
        root = config.read_text("utf-8-sig").strip()
    root = Path(root)
    require(root.is_absolute() and root.is_dir(), "expected absolute tools directory")
    return root.resolve(strict=True)


class Selection(NamedTuple):
    name: str
    version: str
    sha256: str
    path: Path

    def passport(self):
        return dict(name=self.name, version=self.version, sha256=self.sha256)

    def verify(self):
        require(self.path.is_file() and digest(self.path) == self.sha256,
                f"{self.name} {self.version}: SHA-256 mismatch")
        return self


def resolve(name, *, role="current", passport=None, override=None, root=None, book=BOOK):
    tools = validate(read(book))
    require(name in tools, "no launch profile for " + name)
    tool = tools[name]
    versions = tool["versions"]
    version = tool[role] if role in ("current", "previous") else tool["pins"].get(role)
    require(version is not None, "unknown or unavailable role " + role)
    require(passport is None or override is None, "choose passport or override")
    if passport is not None:
        require(isinstance(passport, dict) and passport.get("name") == name, "wrong tool passport")
        selected = passport.get("version")
        require(isinstance(selected, str) and selected in versions, "missing pinned version")
        require(role == "current" or selected == version, "conflicting pinned version")
        version = selected
    if override is not None:
        path = Path(override).resolve(strict=True)
        sha = digest(path)
        matches = [v for v, record in versions.items() if record["sha256"] == sha]
        require(matches and (role == "current" or matches[0] == version), "unapproved override")
        version = matches[0]
    else:
        base = tool_root(root)
        path = base
        for part in versions[version]["path"].split("/"):
            path = path / part
            info = path.lstat()
            reparse = getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            require(not stat.S_ISLNK(info.st_mode) and not reparse, "tool path contains a link")
        require(path.resolve(strict=True).is_relative_to(base), "outside tools root")
    selection = Selection(name, version, versions[version]["sha256"], path)
    require(passport is None or passport == selection.passport(), "tool passport mismatch")
    return selection.verify()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("name")
    cli.add_argument("--root", type=Path)
    cli.add_argument("--role", default="current")
    cli.add_argument("--passport", type=Path)
    cli.add_argument("--path", action="store_true", help="print the verified local path only")
    args = cli.parse_args()
    try:
        pin = read(args.passport) if args.passport else None
        if args.passport:
            require(isinstance(pin, dict), "invalid passport")
        result = resolve(args.name, role=args.role, passport=pin, root=args.root)
        print(result.path if args.path else json.dumps(result.passport(), ensure_ascii=False))
    except (ValueError, KeyError, OSError, TypeError) as error:
        cli.error(str(error))
