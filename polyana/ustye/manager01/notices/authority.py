"""Решения о допустимости действий. Ничего не запускает и не останавливает."""
from dataclasses import dataclass

from receiver import protocol as p

# Разрешения зависят от назначения. Неизвестная операция всегда закрыта.
ROUTINE = frozenset({"read_local", "compare", "log_observation", "draft_digest"})
REQUESTS = frozenset({"research", "helper", "resume"})
OWNER = frozenset({"game_design", "art_direction", "release", "raise_limits"})
EXTERNAL = frozenset({"archive", "move_thread", "mark_cleanup", "delete_files",
                      "send_to_thread", "change_unread", "schedule", "windows_push"})


@dataclass(frozen=True)
class Pause:
    run: str
    checkpoint: str | None
    verified_error: bool
    significant_loss: bool
    recoverable: bool
    isolated: bool


def pause_policy(order, evidence):
    """Проверить последний снимок конкретного поручения, а не сходство описаний."""
    if not order or not evidence or order.get("state") != "running":
        return "hold"
    if not evidence.run or evidence.run != order.get("run") or order.get("issues"):
        return "verify"
    if not order.get("changes") or evidence.verified_error is not True:
        return "verify"
    if evidence.significant_loss is not True:
        return "warn"
    if not evidence.checkpoint or evidence.recoverable is not True or evidence.isolated is not True:
        return "alert"
    p.token(evidence.checkpoint)
    return "pause_at_checkpoint"


def decide(action, *, order=None, evidence=None):
    if action in ROUTINE:
        return "routine"
    if action in REQUESTS:
        return "ask_author"
    if action == "pause":
        return pause_policy(order, evidence)
    if action in OWNER:
        return "author_only"
    if action in EXTERNAL:
        return "outside_manager"
    return "deny"


def urgent_preview(order, evidence):
    """Только обезличенный текст для оценки срочности. Вызовов ОС нет."""
    if pause_policy(order, evidence) == "alert":
        return "Управляющий · есть риск потери работы. Подробности у Управляющего."
    return None
