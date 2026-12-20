"""Own BM25 implementation (no dependencies) with two tokenizers.

baseline : lowercase alphanumeric split ("2026-11-14" -> 2026, 11, 14).
improved : date/month canonicalisation (every spelling of a date becomes ONE
           token such as d20261114) + stopword removal. Applied identically
           to documents and queries.
"""
import math
import re
from collections import Counter

from .docs import Doc

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
     "december"], 1)}
MONTH_ALT = "|".join(sorted(list(MONTHS) + [m[:3] for m in MONTHS] + ["sept"], key=len, reverse=True))
_MON = lambda s: MONTHS[next(m for m in MONTHS if m.startswith(s[:3]))]  # noqa: E731

_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_DMY = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({MONTH_ALT})\.?,?\s+(\d{{4}})\b", re.I)
_MDY = re.compile(rf"\b({MONTH_ALT})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})\b", re.I)
_MY = re.compile(rf"\b({MONTH_ALT})\.?\s+(\d{{4}})\b", re.I)
_YM = re.compile(r"\b(\d{4})-(\d{2})\b")

STOPWORDS = set("""a an the of on in for to is was were are be by and or what which who how much many did does do
 total sold from at as with me tell give show""".split())
# NOTE "total"/"sold" are stopwords only in the improved tokenizer; they carry little signal in this corpus.


def canonicalise_dates(text: str) -> str:
    t = text
    t = _ISO.sub(lambda m: f" d{m[1]}{m[2]}{m[3]} ", t)
    t = _DMY.sub(lambda m: f" d{m[3]}{_MON(m[2].lower()):02d}{int(m[1]):02d} ", t)
    t = _MDY.sub(lambda m: f" d{m[3]}{_MON(m[1].lower()):02d}{int(m[2]):02d} ", t)
    t = _MY.sub(lambda m: f" m{m[2]}{_MON(m[1].lower()):02d} ", t)
    t = _YM.sub(lambda m: f" m{m[1]}{m[2]} ", t)
    return t


def tokenize_baseline(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def tokenize_improved(text: str) -> list[str]:
    toks = re.findall(r"[a-z0-9]+", canonicalise_dates(text).lower())
    return [t for t in toks if t not in STOPWORDS]


TOKENIZERS = {"baseline": tokenize_baseline, "improved": tokenize_improved}


class BM25:
    def __init__(self, docs: list[Doc], tokenizer: str = "baseline", k1: float = 1.5, b: float = 0.75):
        self.docs, self.tok, self.k1, self.b = docs, TOKENIZERS[tokenizer], k1, b
        self.tf = [Counter(self.tok(d.text)) for d in docs]
        self.len = [sum(c.values()) for c in self.tf]
        self.avg = sum(self.len) / len(docs)
        df = Counter()
        for c in self.tf:
            df.update(c.keys())
        n = len(docs)
        self.idf = {t: math.log(1 + (n - v + 0.5) / (v + 0.5)) for t, v in df.items()}

    def rank(self, query: str) -> list[tuple[Doc, float]]:
        q = self.tok(query)
        scores = []
        for i, c in enumerate(self.tf):
            s = 0.0
            for t in q:
                f = c.get(t)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
            scores.append(s)
        order = sorted(range(len(self.docs)), key=lambda i: (-scores[i], i))  # stable tie-break
        return [(self.docs[i], scores[i]) for i in order]
