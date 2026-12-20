from ai.erp_assistant import metrics as m
from ai.erp_assistant.answerer import ExtractiveAnswerer, make_answerer
from ai.erp_assistant.docs import Doc
from ai.erp_assistant.retriever import BM25, canonicalise_dates, tokenize_improved


def test_recall_and_mrr():
    ranked = ["a", "b", "c", "d"]
    assert m.recall_at_k(ranked, ["c"], 2) == 0.0
    assert m.recall_at_k(ranked, ["c"], 3) == 1.0
    assert m.recall_at_k(ranked, ["a", "d"], 3) == 0.5
    assert m.reciprocal_rank(ranked, ["c", "d"]) == 1 / 3
    assert m.reciprocal_rank(ranked, ["zzz"]) == 0.0


def test_answer_exact():
    assert m.answer_exact("1,234.50", "1234.50", "number")
    assert not m.answer_exact("1,234.60", "1234.50", "number")
    assert m.answer_exact("ravi transports", "Ravi Transports", "entity")
    assert not m.answer_exact("", "5", "number")


def test_faithfulness_flags_invented_values():
    ctx = "Total litres sold: 2,345.67\nTop fuel by litres: Diesel"
    assert m.faithfulness("Diesel sold 2,345.67 litres", ctx) == 1.0
    assert m.faithfulness("Diesel sold 9,999.00 litres", ctx) < 1.0
    assert m.faithfulness("Petrol sold 2,345.67 litres", ctx) < 1.0


def test_date_spellings_share_one_token():
    forms = ["2026-11-14", "14 November 2026", "14 Nov 2026", "November 14, 2026", "Nov 14 2026"]
    assert {tuple(tokenize_improved(f)) for f in forms} == {("d20261114",)}
    assert "m202610" in canonicalise_dates("October 2026") and "m202610" in canonicalise_dates("2026-10")


def test_bm25_prefers_matching_doc_and_is_stable():
    docs = [Doc("1", "x", "Diesel litres sold 10"), Doc("2", "x", "Petrol litres sold 20"), Doc("3", "x", "unrelated")]
    r = BM25(docs, "baseline").rank("petrol litres")
    assert r[0][0].id == "2"
    assert [d.id for d, _ in BM25(docs, "baseline").rank("zzz")] == ["1", "2", "3"]


def test_extractive_answerer_and_no_key_fallback(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    doc = Doc("shift:x", "shift", "Title line: ignored\nTotal litres sold: 100.00\nTop fuel by litres: Diesel")
    a = ExtractiveAnswerer()
    assert a.answer("How many litres were sold?", [doc]).value == "100.00"
    assert a.answer("Which fuel sold the most litres?", [doc]).value == "Diesel"
    assert make_answerer(use_llm=True).name == "extractive"
