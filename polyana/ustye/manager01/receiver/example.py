"""Учебный источник. Эталон, независимые ходы и сообщения лежат в разных файлах."""
from pathlib import Path

from . import mail, protocol as p

EXAMPLE = Path(__file__).resolve().parents[1] / "example"


def load(name):
    return p.decode((EXAMPLE / (name + ".json")).read_bytes())


def seed(root, turns=None):
    if turns is None:
        turns = load("turns")
    for thread, spec in p.SOURCES.items():
        if spec["mode"] == "offline":
            continue
        path = root / "feed" / thread
        path.mkdir()
        entries = []
        for t in turns.get(thread, []):
            raw = p.encode({"items": t["items"]}).encode()
            sha = p.digest(raw)
            mail.atomic(path / (sha + ".json"), raw)
            entries.append({"id": t["id"], "at": t["at"], "sha": sha})
        index = {"project": p.PROJECT, "host": "local", "root": spec["root"],
                 "thread": thread, "complete": True, "turns": entries}
        mail.atomic(path / "index.json", p.encode(index).encode())


def open_message(root, m):
    return mail.begin(root, m["thread"], m["turn"], m["work"],
                      recovery=p.SOURCES[m["thread"]]["mode"] == "scan")["ticket"]


def submit(root, m, ticket=None, *, enqueue_only=False):
    return mail.send(root, ticket or open_message(root, m), m["item"], m.get("slot", 0),
                     m["kind"], m["change"], enqueue_only=enqueue_only)
