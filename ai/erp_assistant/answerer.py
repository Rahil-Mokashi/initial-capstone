"""Answerers.

ExtractiveAnswerer : deterministic, offline. Picks the "Label: value" line in the
                     retrieved docs whose label best overlaps the question.
GeminiAnswerer     : optional; only constructed if GEMINI_API_KEY is set. NEVER used
                     by CI and NOT TESTED in this repo (no key was available).
"""
import json
import os
import re
import urllib.request
from dataclasses import dataclass

from .docs import Doc

_STOP = set("""a an the of on in for to is was were are be by and or what which who how much many did does do
 me tell give show at as with it this that""".split())
_ENTITY_LABEL = ("top ", "highest ", "lowest ")
_SYN = {"most": "top", "largest": "highest", "biggest": "highest", "greatest": "highest", "maximum": "highest",
        "smallest": "lowest", "least": "lowest", "minimum": "lowest", "balance": "outstanding", "owed": "outstanding",
        "owes": "outstanding", "revenue": "amount", "earned": "amount", "salary": "pay", "paid": "pay"}


@dataclass
class Answer:
    value: str
    text: str
    sources: list[str]


def _words(s: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-z0-9]+", s.lower()):
        if w not in _STOP:
            out.append(_SYN.get(w, w))
    return out


class ExtractiveAnswerer:
    name = "extractive"

    def answer(self, question: str, retrieved: list[Doc]) -> Answer:
        qw = set(_words(question))
        entity_q = bool(re.match(r"\s*(which|who|whose)\b", question, re.I))
        best, best_score = None, -1.0
        for rank, d in enumerate(retrieved):
            for line in d.text.split("\n")[1:]:
                if ": " not in line:
                    continue
                label, value = line.split(": ", 1)
                if entity_q != label.lower().startswith(_ENTITY_LABEL):
                    continue
                lw = set(_words(label))
                if not lw:
                    continue
                overlap = len(lw & qw)
                score = overlap / len(lw) + 0.5 * overlap + 0.2 / (rank + 1)
                if score > best_score:
                    best, best_score = (label, value, d), score
        if not best:
            return Answer("", "I could not find that in the retrieved documents.", [])
        label, value, d = best
        value = value.split(", classification")[0]
        return Answer(value, f"{label}: {value}", [d.id])


class GeminiAnswerer:
    """Optional generator (REST, stdlib only). UNTESTED: requires GEMINI_API_KEY."""
    name = "gemini"

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.key = api_key or os.environ["GEMINI_API_KEY"]
        self.model = model or os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")

    def answer(self, question: str, retrieved: list[Doc]) -> Answer:
        ctx = "\n\n".join(f"[{d.id}]\n{d.text}" for d in retrieved)
        prompt = ("Answer the question using ONLY the context. Reply with just the value (a number as shown, or a "
                  "name). If the context lacks the answer reply exactly: UNKNOWN\n\n"
                  f"Context:\n{ctx}\n\nQuestion: {question}\nAnswer:")
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            data=json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0}}).encode(),
            headers={"Content-Type": "application/json", "x-goog-api-key": self.key})
        with urllib.request.urlopen(req, timeout=60) as r:
            out = json.load(r)
        text = out["candidates"][0]["content"]["parts"][0]["text"].strip()
        return Answer("" if text == "UNKNOWN" else text, text, [d.id for d in retrieved])


def make_answerer(use_llm: bool = False):
    if use_llm and os.environ.get("GEMINI_API_KEY"):
        return GeminiAnswerer()
    return ExtractiveAnswerer()
