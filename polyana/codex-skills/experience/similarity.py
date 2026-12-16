"""Local CPU retrieval adapted from the frozen experience-lab pilot. No downloads."""

import hashlib
import re
import unicodedata
from pathlib import Path

MODEL = Path("outputs/experience-lab/model")
HASHES = {
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
    "onnx/model_quantized.onnx": "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193",
}
NEG = re.compile(r"\b(?:не|нет|нельзя|без|никогда|запрещ\w*|отсутств\w*|исключ\w*)\b")
OPPOSITES = [
    ("включ", "исключ"),
    ("включ", "выключ"),
    ("разреш", "запрещ"),
    ("сохран", "удал"),
    ("утвержд", "отклон"),
    ("добав", "убра"),
]
UNCERTAIN = r"^(?:это|оставь тот же|как (?:обычно|раньше)|возьми предыдущ|в новой версии это|проверил этим|сделай как)"
NUM = re.compile(r"(?<!\w)[+\-−]?\d+(?:[.,]\d+)?\s*(?:%|см\b|мм\b|мс\b|м\b|с\b|°)?")
IDENT = re.compile(
    r"\b(?:[a-zA-Z]+[0-9][a-zA-Z0-9_.]*|[a-zA-Z][a-zA-Z0-9]*_[a-zA-Z0-9_]+)\b"
)


def canonical(text):
    s = " ".join(unicodedata.normalize("NFC", text).split())
    # Case, signs, numbers and interrogative punctuation can change an instruction.
    return s[:-1] if s.endswith(".") and not s.endswith("..") else s


def grams(text):
    t = " " + canonical(text).casefold() + " "
    return {t[i : i + 3] for i in range(len(t) - 2)}


def dice(a, b):
    x, y = grams(a), grams(b)
    return 2 * len(x & y) / max(1, len(x) + len(y))


def flags(a, b):
    x, y = (canonical(v).casefold() for v in (a, b))
    notes = []
    if any(re.match(UNCERTAIN, s) or len(s.split()) < 3 for s in (x, y)):
        notes.append("мало контекста")
    if len(NEG.findall(x)) != len(NEG.findall(y)):
        notes.append("различаются отрицания")
    if any((u in x and v in y) or (v in x and u in y) for u, v in OPPOSITES) and x != y:
        notes.append("возможны противоположные действия")
    nums = lambda t: [m.strip().replace(",", ".") for m in NUM.findall(t)]
    if nums(x) != nums(y):
        notes.append("сверить числа и единицы")
    if set(IDENT.findall(a)) != set(IDENT.findall(b)):
        notes.append("сверить версии и идентификаторы")
    if any(
        s in x + y for s in ("автор", "выбран", "принят", "утвержд", "рабочая версия")
    ):
        notes.append("нужно решение автора")
    return notes


class Matcher:
    def __init__(self, root):
        self.model = None
        self.warning = ""
        try:
            self._load(root)
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            self.model = None
            self.warning = f"Только текстовый поиск. Проверьте окружение и модель ({type(exc).__name__})."

    def _load(self, root):
        import numpy as np
        import onnxruntime as rt
        from tokenizers import Tokenizer

        self.np = np
        folder = root / MODEL
        for rel, expected in HASHES.items():
            f = folder / rel
            if f.resolve(strict=True) != f or f.stat().st_size > 160_000_000:
                raise ValueError("Недопустимый файл модели")
            with f.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                    raise ValueError("Изменился файл модели")
        options = rt.SessionOptions()
        options.intra_op_num_threads = 3
        options.inter_op_num_threads = 1
        self.model = rt.InferenceSession(
            str(folder / "onnx/model_quantized.onnx"),
            options,
            providers=["CPUExecutionProvider"],
        )
        self.tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.cache = {}

    def vector(self, text):
        np = self.np
        if text not in self.cache:
            if len(text) > 3000 or not text.strip():
                raise ValueError(
                    "Разбейте пояснение на короткие проверяемые утверждения"
                )
            enc = self.tok.encode("query: " + text)
            if len(enc.ids) > 512:
                raise ValueError("Слишком длинная запись")
            # One at a time: dynamic quantization must not depend on other candidates.
            arg = {
                k: np.asarray([v], dtype=np.int64)
                for k, v in (
                    ("input_ids", enc.ids),
                    ("attention_mask", enc.attention_mask),
                    ("token_type_ids", enc.type_ids),
                )
            }
            out = self.model.run(["last_hidden_state"], arg)[0][0]
            vec = out[np.array(enc.attention_mask, dtype=bool)].mean(axis=0)
            self.cache[text] = vec / np.linalg.norm(vec)
        return self.cache[text]

    def score(self, a, b):
        if self.model is None:
            return None
        try:
            return round(float(self.vector(a) @ self.vector(b)), 6)
        except ValueError:
            self.warning = (
                "Есть длинная запись. Для неё доступен только текстовый поиск."
            )
            return None


def top(query, items, matcher):
    rows = []
    for item in items:
        text = item["description"]
        rows.append(
            dict(
                item,
                lex=round(dice(query, text), 6),
                semantic=matcher.score(query, text),
            )
        )
    # Reciprocal rank fusion. The score determines reading order only.
    for field in ("lex", "semantic"):
        candidates = [r for r in rows if r[field] is not None and r[field] > 0]
        for i, row in enumerate(sorted(candidates, key=lambda r: -r[field]), 1):
            row["rank"] = row.get("rank", 0) + 1 / (10 + i)
    return sorted(
        (r for r in rows if "rank" in r),
        key=lambda r: (-r["rank"], -(r["semantic"] or 0)),
    )[:3]
