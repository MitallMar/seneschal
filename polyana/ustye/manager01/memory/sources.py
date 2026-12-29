"""Versioned, local-only document search. No worktree changes or network calls."""
import re
import subprocess
from pathlib import Path

from storage import REPO, excluded_branches, now, observe, require

MAIN = "codex/anna-c1"
# Only the shared references used by the Ustye multi-view workflow.
ART_REFERENCES = {"polyana/comfy/IMAGE_TO_3D.md", "polyana/comfy/REFERENCE_TO_VIEWS.md",
                  "polyana/comfy/pixal_orc/README.md", "polyana/comfy/pixal_kryazh/README.md"}
HISTORY = ("codex/ustye", "codex/guild-concepts", "codex/dolya-iskatelya", "codex/hound-fk27")
COMMON = ("polyana/tools/workflows/", "polyana/tools/lab-stats/", "polyana/tools/capture01/",
          "polyana/tools/model-check/", "polyana/comfy/pixal_ustye/", "polyana/comfy/klein_mv/",
          "polyana/codex-skills/packages/ustye-checks/", "polyana/codex-skills/packages/dolya-art/",
          "polyana/codex-skills/packages/motion-validation/",
          "polyana/codex-skills/packages/creature-workshop/",
          "polyana/codex-skills/packages/equipment-workshop/")
LABS = ("dolya/", "dolya-", "stress05/", "combat-lab/", "depth-lab/", "chart-lab/",
        "expedition-lab/", "resource-lab/", "route-lab/", "world-perf/")
PRIVATE = re.compile(r"docs/[A-Za-z0-9._-]+\.md\Z")


def allowed(branch, path):
    if not path.endswith(".md") or ".." in path or "\\" in path:
        return False
    if branch.startswith("reports/"):
        return bool(PRIVATE.fullmatch(path))
    if branch == MAIN:
        return path in ART_REFERENCES or path.startswith(("polyana/ustye/", *COMMON))
    if branch == "codex/ustye":
        return path.startswith("ustye/")
    if branch == "codex/hound-fk27":
        return path.startswith("polyana/ustye/hound-fk27/")
    if branch == "codex/guild-concepts":
        return path.startswith("docs/design/filial/")
    if branch == "main":
        return path in {"docs/design/README.md", "docs/design/koncept-3.md"}
    if branch == "lore2":
        return path in {"kanon/README.md", "kanon/01-priliv.md", "kanon/02-magiya.md", "kanon/03-labirinty.md",
                        "kanon/04-labirinty-dobycha.md", "kanon/07-narody.md", "kanon/08-bogi.md",
                        "kanon/10-dengi.md", "yadro.md", "kraya/kadrum.md",
                        "teksty/62.md", "teksty/110.md", "teksty/175.md"}
    if branch == "lore":
        return path in {"README.md", "istochniki/labirinty-veshchestvo-21.11.md"}
    return (branch.startswith(("codex/cavern05-", "codex/u19-")) or
            branch == "codex/dolya-iskatelya") and path.startswith(LABS)


def git(root, *args, data=None):
    command = ["git", "--no-optional-locks", "-C", str(root), "-c", "core.quotepath=false", *args]
    p = subprocess.run(command, capture_output=True, input=data, timeout=60)
    require(not p.returncode, "Нет доступа к версии или ветке")
    return p.stdout


def read_blobs(root, hashes):
    raw = git(root, "cat-file", "--batch", data="".join(h + "\n" for h in hashes).encode("ascii"))
    at = 0
    for digest in hashes:
        end = raw.index(b"\n", at)
        name, kind, size = raw[at:end].decode().split()
        require(kind == "blob" and name == digest, "Не совпала версия файла")
        at = end + 1
        yield raw[at:at+int(size)].decode("utf-8-sig")
        at += int(size) + 1
    require(at == len(raw), "Лишние данные в ответе Git")


def chunks(body):
    """Keep 1-based line numbers even for long, single-line paragraphs."""
    heading, start, part, length = "", 1, [], 0
    for i, line in enumerate(body.splitlines(), 1):
        header = bool(re.match(r"^#{1,6}\s", line))
        if header or length >= 1400 or (line.startswith("**") and length > 350):
            if part and any(part):
                yield start, i-1, heading, "\n".join(part)
            start, part, length = i, [], 0
        if header:
            heading = line.lstrip("# ").strip()
        length += len(line)
        part.append(line)
    if part and any(part):
        yield start, start + len(part) - 1, heading, "\n".join(part)


def add_doc(c, branch, rev, path, digest, body):
    require(allowed(branch, path), "Путь за границей")
    doc = c.execute("INSERT INTO docs(branch,rev,path,blob,active,inspected) VALUES(?,?,?,?,1,?)",
                    (branch, rev, path, digest, now())).lastrowid
    for line, until, heading, text in chunks(body):
        idx = c.execute("INSERT INTO sections(doc,line,until,heading) VALUES(?,?,?,?)",
                        (doc, line, until, heading)).lastrowid
        c.execute("INSERT INTO paragraphs(rowid,title,body) VALUES(?,?,?)",
                  (idx, path + " " + heading, text))
    return doc


def inspect_branch(c, root, name, rev, rescan=False):
    require(name not in excluded_branches(c), "Ветка вне текущей области")
    require(re.fullmatch(r"[a-f0-9]{40,64}", rev), "Нужна полная версия")
    previous = c.execute("SELECT tip FROM branches WHERE name=?", (name,)).fetchone()
    if previous and previous[0] == rev and not rescan:
        c.execute("UPDATE branches SET inspected=?,warning=NULL WHERE name=?", (now(), name))
        return 0
    tree = git(root, "ls-tree", "-r", "-z", rev, "--", "docs" if name.startswith("reports/") else ".")
    wanted = {}
    for pair in tree.decode("utf-8").split("\0"):
        if not pair:
            continue
        meta, path = pair.split("\t", 1)
        if allowed(name, path) and meta.startswith("100"):
            wanted[path] = meta.split()[-1]
    require(wanted, "Нет разрешённых документов")
    fresh = {}
    for old in c.execute("SELECT * FROM docs WHERE branch=? AND active", (name,)):
        if wanted.get(old["path"]) == old["blob"]:
            del wanted[old["path"]]
            continue
        c.execute("UPDATE docs SET active=0 WHERE id=?", (old["id"],))
        observe(c, None, "recheck", [old["id"], old["blob"], wanted.get(old["path"])])
    for path, digest in wanted.items():
        if not c.execute("UPDATE docs SET active=1 WHERE branch=? AND rev=? AND path=?",
                         (name, rev, path)).rowcount:
            fresh[path] = digest
    for (path, digest), text in zip(fresh.items(), read_blobs(root, fresh.values()), strict=True):
        add_doc(c, name, rev, path, digest, text)
    c.execute("INSERT OR REPLACE INTO branches VALUES(?,?,?,NULL)", (name, rev, now()))
    observe(c, None, "tip", [name, previous[0] if previous else None, rev, len(fresh)])
    return len(fresh)


def index(c, root=REPO, reports=(), rescan=False):
    require(Path(git(root, "rev-parse", "--show-toplevel").decode().strip()).resolve() == root.resolve(),
            "Уточните корень Git")
    names = {MAIN, *HISTORY, "lore", "lore2", "main"}
    for series, endings in (("u19", "atlas charts classes combat depth prologue world"),
                            ("cavern05", "box fix stress smooth")):
        names.update("codex/" + series + "-" + s for s in endings.split())
    private = bool(reports)
    if private:
        names = set(reports)
        require(all(re.fullmatch("codex/[a-z0-9-]+", n) for n in names), "Недопустимая ветка")
    result = {}
    excluded = excluded_branches(c)
    for ref in sorted(names):
        name = "reports/" + ref if private else ref
        if name in excluded:
            continue
        try:
            rev = git(root, "rev-parse", "--verify", "refs/remotes/origin/" + ref).decode().strip()
            with c:
                result[name] = inspect_branch(c, root, name, rev, rescan)
        except (ValueError, OSError, subprocess.SubprocessError) as e:
            result[name] = str(e)[:100]
            with c:
                c.execute("INSERT INTO branches(name,warning) VALUES(?,?) ON CONFLICT(name)"
                          " DO UPDATE SET warning=excluded.warning", (name, result[name]))
    return result
