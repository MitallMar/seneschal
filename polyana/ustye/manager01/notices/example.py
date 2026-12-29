"""Проба на трёх поручениях этапа 02. Ни одного обращения к рабочим тредам."""
from contextlib import closing
from dataclasses import replace
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from coordination import demo, relay, study
from notices import authority, inbox
from receiver import protocol as p


def reviewed(db):
    for channel in inbox.CHANNELS:
        inbox.progress(db, channel, 1, 1)


def changed_order(db):
    """Два исполнителя получили изменение. Решение о партии требуется одно."""
    for name in study.ORDERS:
        demo._worker(db, name, "accept")
        demo.start(db, name)
    receipt = study.rule(db, study.FIELD, "В походе крепим щит скобой.")
    p.require(receipt["status"] == "applied")
    affected = [job for job in study.ORDERS if relay.inbox(db, job+"-lab")]
    p.require(affected == ["fit", "cost"])
    return relay.view(db, "cost")


def proposal(order):
    change, = order["changes"]
    return {"work": order["work"], "topic": "purchase", "version": change["revision"],
            "action": "research", "source": change["to"],
            "goal": "Проверить запас металла для всей партии щитов.",
            "finding": "В походе утверждена скоба. Смета на один щит ещё исходит из ремня.",
            "basis": "Утверждённое крепление походного щита.",
            "impact": "Неясно, хватит ли металла на всю партию.",
            "consequence": "При нехватке предложить изменить план закупки, иначе оставить прежний."}


def response(db, key, choice, ref, *, channel="bench-b", **kwargs):
    inbox.answer(db, key, channel=channel, ref=ref, role="author", verified=True,
                 action="research", choice=choice, **kwargs)


def exercise(*, incomplete=False):
    with closing(study.issued()) as db:
        inbox.install(db)
        reviewed(db)
        order = changed_order(db)
        evidence = authority.Pause(order["run"], "saved-inputs", True, True, True, True)
        risk = authority.urgent_preview(order, replace(evidence, checkpoint=None))
        request = proposal(order)
        key = inbox.consider(db, request, checked=True)
        p.require(key == inbox.consider(db, request, checked=True))
        before = inbox.permission(db, request)
        a, b, c = inbox.CHATS
        p.require(inbox.reserve(db, a, "reply-a", author_turn=True) == 1)
        hint = inbox.render(db, a, "reply-a")
        inbox.confirm(db, a, "reply-a", "message-a")
        after_hint = inbox.permission(db, request)
        second = inbox.reserve(db, b, "reply-b", author_turn=True)
        if incomplete:
            inbox.progress(db, b, 2, 1)
        reminders = inbox.digest(db, inbox.MANAGER)
        response(db, key, "discuss", "words-b")
        discuss = inbox.permission(db, request)
        response(db, key, "approve", "words-c", channel=c, previous="words-b")
        after_reply = inbox.permission(db, request)
        third = inbox.reserve(db, c, "reply-c", author_turn=True)
        return {"affected": 2, "hint": hint, "other_hints": second + third,
                "manager_before_answer": len(reminders["remind"]),
                "to_verify": len(reminders["verify"]), "before": before, "after_hint": after_hint,
                "discuss": discuss, "after_answer": after_reply,
                "different_action": inbox.permission(db, {**request, "action": "helper"}),
                "manager_after_answer": len(inbox.digest(db, inbox.MANAGER)["remind"]),
                "pause": authority.pause_policy(order, evidence), "urgent_preview": risk}


if __name__ == "__main__":
    if sys.argv[1:] == ["--urgent-text"]:
        print(exercise()["urgent_preview"])
    else:
        print(p.encode(exercise(incomplete="--incomplete" in sys.argv)))
