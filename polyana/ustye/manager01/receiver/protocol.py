"""Учебный протокол. Никаких путей, сетевых запросов и действий из сообщения."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import re

SCHEMA = 1
PROJECT = "study-02"
LIMIT = 16_384
KINDS = {"progress", "decision", "waiting", "paused", "handoff", "accepted",
         "finished", "reopened", "correction"}
PUBLICATION = {"not_required", "local_only", "required", "commit", "confirmed", "failed"}
CLEANUP = {"unknown", "none", "keep", "checking", "marked", "cancelled",
           "partial", "deleted", "review"}
SOURCES = {
    # Фиксированный учебный список. Имена корней логические, не пути.
    "studio-a": {"root": "design", "mode": "reports", "works": ["shield", "strap"]},
    "bench-b": {"root": "workshop", "mode": "reports", "works": ["fit", "shield", "strap"]},
    "old-c": {"root": "legacy", "mode": "scan", "works": ["shield", "memo"]},
    "quiet-d": {"root": "closed", "mode": "offline", "works": ["remote"]},
}
OWNERS = {"shield": "studio-a", "strap": "studio-a", "fit": "bench-b",
          "memo": "old-c", "remote": "quiet-d"}


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return sha256(value if isinstance(value, bytes) else encode(value).encode()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def require(ok, code="invalid_fields"):
    if not ok:
        raise ValueError(code)


def decode(raw):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "duplicate_field")
        return result

    obj = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    encode(obj).encode()  # отклонить нечисловые константы и непарные суррогаты
    return obj


def fields(obj, needed, optional=""):
    require(type(obj) is dict and set(needed.split()) <= obj.keys()
            <= set((needed + " " + optional).split()))


def token(s):
    require(type(s) is str and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", s), "invalid_id")
    return s


def fingerprint(s):
    require(type(s) is str and re.fullmatch("[0-9a-f]{64}", s), "invalid_digest")
    return s


def number(n):
    require(type(n) is int and 0 <= n < 2**31, "invalid_number")


def line(s, limit=300):
    require(type(s) is str and s.strip() and len(s) <= limit and s.isprintable(), "invalid_text")


def utc(s):
    require(type(s) is str and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d{1,6})?Z", s),
            "invalid_time")
    return datetime.fromisoformat(s)


def operation(e):
    s = e["source"]
    return digest([e["project"], s["host"], s["thread"], s["turn"], s["item"],
                   e["work"], e["kind"], s["slot"]])


def decision(d):
    fields(d, "id status scope text", "previous answers")
    token(d["id"])
    token(d["scope"])
    line(d["text"])
    require(d["status"] in ("proposed", "trial", "approved", "cancelled"))
    if "previous" in d:
        fingerprint(d["previous"])
    if "answers" in d:
        token(d["answers"])
        require(d["status"] != "proposed")


def transfer(t):
    fields(t, "key from to revision")
    for k in ("key", "from", "to"):
        token(t[k])
    number(t["revision"])
    require(t["from"] != t["to"])


def proof(p):
    fields(p, "version property ref result limits")
    for k in ("version", "property", "ref"):
        token(p[k])
    line(p["limits"])
    require(p["result"] in ("pass", "fail"))


def need(n):
    fields(n, "condition", "question who work version property")
    line(n["condition"])
    if "question" in n:
        fields(n, "question who condition")
        token(n["question"])
        token(n["who"])
    else:
        fields(n, "work version property condition")
        for k in ("work", "version", "property"):
            token(n[k])


def obligations(data):
    for k, allowed in (("publication", PUBLICATION), ("cleanup", CLEANUP)):
        if k not in data:
            continue
        item = data[k]
        fields(item, "state why", "receipt repo branch sha report")
        line(item["why"])
        require(token(item["state"]) in allowed)
        if item["state"] in ("confirmed", "commit"):
            fields(item, "state why repo branch sha report")
            require(item["repo"] == "study" and item["branch"] == "sample")
            token(item["report"])
            require(re.fullmatch("[a-f0-9]{40}", item["sha"]))
        elif item["state"] in ("marked", "deleted", "partial", "cancelled"):
            fields(item, "state why receipt")
            token(item["receipt"])
        else:
            fields(item, "state why")


def validate(e):
    require(type(e) is dict and "schema" in e)
    require(type(e["schema"]) is int and e["schema"] == SCHEMA, "unknown_schema")
    fields(e, "schema project source occurred_at event_id operation work base_revision "
              "kind visibility change")
    require(e["project"] == PROJECT and e["visibility"] == "local", "wrong_boundary")
    s = e["source"]
    fields(s, "host root thread turn item slot body via")
    require(s["via"] in ("sender", "reconciliation"), "wrong_boundary")
    for name in ("host", "root", "thread", "turn", "item"):
        token(s[name])
    fingerprint(s["body"])
    number(s["slot"])
    utc(e["occurred_at"])
    fingerprint(e["event_id"])
    number(e["base_revision"])
    token(e["work"])
    kind = token(e["kind"])
    require(kind in KINDS, "unknown_kind")
    require(operation(e) == e["operation"], "wrong_operation")
    d = e["change"]
    extra = {"decision": "decision", "handoff": "transfer left", "accepted": "transfer",
             "waiting": "needs", "paused": "needs last", "reopened": "target reason",
             "correction": "target reason", "finished": "criterion result limits remaining publication cleanup"}
    fields(d, "summary next " + extra.get(kind, ""), "publication cleanup" +
           (" proof" if kind in ("progress", "finished") else ""))
    for name in ("summary", "next", "left", "last", "reason", "criterion", "result", "limits"):
        if name in d:
            line(d[name])
    if "target" in d:
        fingerprint(d["target"])
    if "proof" in d:
        proof(d["proof"])
    if kind == "decision":
        decision(d["decision"])
    if kind in ("handoff", "accepted"):
        transfer(d["transfer"])
    if "needs" in d:
        require(type(d["needs"]) is list and 0 < len(d["needs"]) <= 8)
        for n in d["needs"]:
            need(n)
    if kind == "finished":
        require(type(d["remaining"]) is list and len(d["remaining"]) <= 8)
        for rest in d["remaining"]:
            fields(rest, "owner task")
            token(rest["owner"])
            line(rest["task"])
    obligations(d)
