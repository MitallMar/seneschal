"""Streaming token accounting for dsh headless --json events."""

from decimal import Decimal, ROUND_HALF_UP


def _n(value):
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value if value > 0 else 0


class Meter:
    def __init__(self):
        self._seen = set()
        self._steps = 0
        self._fresh = 0
        self._cached = 0
        self._output = 0
        self._unknown = 0
        self._total = 0
        self._partial = False
        self._final = None

    def feed(self, event: dict) -> None:
        if not isinstance(event, dict):
            return
        if event.get("type") == "final":
            reason = event.get("reason")
            kind = reason.get("kind") if isinstance(reason, dict) else None
            self._final = "completed" if kind == "completed" else "failed"
            return
        if event.get("type") != "status" or event.get("phase") != "step_end":
            return
        turn, step = event.get("turn"), event.get("step")
        if turn is not None and step is not None:
            try:
                key = (turn, step)
                hash(key)
            except TypeError:
                key = None
            if key is not None:
                if key in self._seen:
                    return
                self._seen.add(key)
        self._steps += 1
        usage = event.get("usage")
        if not isinstance(usage, dict):
            self._partial = True
            return
        fresh = _n(usage.get("inputTokens"))
        cached = _n(usage.get("cacheReadTokens"))
        output = _n(usage.get("outputTokens"))
        known = fresh + cached + output
        raw_total = usage.get("totalTokens")
        total = known if raw_total is None else _n(raw_total)
        self._fresh += fresh
        self._cached += cached
        self._output += output
        if total > known:
            self._unknown += total - known
        elif total < known:
            self._partial = True
        self._total += total

    def finish(self) -> dict:
        return {
            "steps": self._steps,
            "fresh": self._fresh,
            "cached": self._cached,
            "output": self._output,
            "unknown": self._unknown,
            "total": self._total,
            "partial": self._partial,
            "status": self._final or "incomplete",
        }


def cost_nano(stats: dict, rates) -> int:
    fresh, cached, output = rates
    amount = (
        Decimal(str(stats.get("fresh", 0))) * Decimal(str(fresh))
        + Decimal(str(stats.get("cached", 0))) * Decimal(str(cached))
        + Decimal(str(stats.get("output", 0))) * Decimal(str(output))
    )
    return int(amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
