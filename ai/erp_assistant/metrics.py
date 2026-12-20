"""Retrieval + answer metrics."""
import re

_NUM = re.compile(r"\d[\d,]*\.?\d*")
_CAP = re.compile(r"\b[A-Z][A-Za-z]*(?:-\d+)?\b")


def recall_at_k(ranked_ids: list[str], gold: list[str], k: int) -> float:
    return len(set(ranked_ids[:k]) & set(gold)) / len(gold)


def reciprocal_rank(ranked_ids: list[str], gold: list[str]) -> float:
    for i, d in enumerate(ranked_ids, 1):
        if d in gold:
            return 1.0 / i
    return 0.0


def to_float(s: str) -> float | None:
    m = _NUM.search(s.replace("₹", "").replace("Rs.", ""))
    if not m:
        return None
    try:
        return float(m.group(0).replace(",", "").rstrip("."))
    except ValueError:
        return None


def answer_exact(value: str, truth: str, kind: str) -> bool:
    if kind == "number":
        a, b = to_float(value), to_float(truth)
        return a is not None and b is not None and abs(a - b) < 0.005
    return value.strip().lower() == truth.strip().lower()


def faithfulness(answer_text: str, context: str) -> float:
    """Fraction of numbers and capitalised entities in the answer that literally appear in
    the retrieved context. 1.0 when the answer has none. Note: the extractive answerer
    copies from context, so this is ~1.0 by construction; it matters for the LLM path."""
    ctx_nums = {n.replace(",", "").rstrip(".") for n in _NUM.findall(context)}
    items = []
    for n in _NUM.findall(answer_text):
        items.append(n.replace(",", "").rstrip(".") in ctx_nums)
    ctx_low = context.lower()
    for w in _CAP.findall(answer_text):
        items.append(w.lower() in ctx_low)
    return sum(items) / len(items) if items else 1.0
