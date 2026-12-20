"""Run the golden-set evaluation.

    python -m ai.erp_assistant.eval                      # baseline vs improved, offline
    python -m ai.erp_assistant.eval --thresholds ai/erp_assistant/thresholds.json   # CI gate
    GEMINI_API_KEY=... python -m ai.erp_assistant.eval --llm   # optional, untested path
"""
import argparse
import json
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

from .answerer import make_answerer
from .build_db import build_demo_db
from .docs import build_documents
from .golden import build_golden
from .metrics import answer_exact, faithfulness, recall_at_k, reciprocal_rank
from .retriever import BM25

HERE = Path(__file__).resolve().parent
METRICS = ["recall@1", "recall@3", "recall@5", "mrr", "exact", "faithfulness"]


def evaluate(docs, golden, tokenizer: str, k: int, answerer) -> dict:
    ret = BM25(docs, tokenizer)
    rows = []
    for q in golden:
        ranked = [d for d, _ in ret.rank(q.question)]
        ids = [d.id for d in ranked]
        top = ranked[:k]
        ans = answerer.answer(q.question, top)
        rows.append({
            "id": q.id, "category": q.category, "question": q.question, "truth": q.truth, "gold_docs": q.gold_docs,
            "retrieved": ids[:k], "answer": ans.value,
            "recall@1": recall_at_k(ids, q.gold_docs, 1), "recall@3": recall_at_k(ids, q.gold_docs, 3),
            "recall@5": recall_at_k(ids, q.gold_docs, 5), "mrr": reciprocal_rank(ids, q.gold_docs),
            "exact": float(answer_exact(ans.value, q.truth, q.kind)),
            "faithfulness": faithfulness(ans.text, "\n".join(d.text for d in top)),
        })
    agg = lambda rs: {m: round(sum(r[m] for r in rs) / len(rs), 4) for m in METRICS}  # noqa: E731
    by_cat = defaultdict(list)
    for r in rows:
        by_cat[r["category"]].append(r)
    return {"tokenizer": tokenizer, "k": k, "n": len(rows), "overall": agg(rows),
            "by_category": {c: {"n": len(v), **agg(v)} for c, v in sorted(by_cat.items())}, "per_question": rows}


def table(results: list[dict]) -> str:
    head = f"{'config':<10} {'n':>3} " + " ".join(f"{m:>12}" for m in METRICS)
    lines = [head, "-" * len(head)]
    for r in results:
        lines.append(f"{r['tokenizer']:<10} {r['n']:>3} " + " ".join(f"{r['overall'][m]:>12.3f}" for m in METRICS))
    return "\n".join(lines)


def markdown(results: list[dict], answerer_name: str, n_docs: int) -> str:
    out = ["# ERP RAG assistant - evaluation results", "",
           f"Answerer: `{answerer_name}`. Documents: {n_docs}. Questions: {results[0]['n']}. Top-k fed to answerer: {results[0]['k']}.",
           "Data: FAKE seeded demo DB. Ground truth computed from the DB by code.", "",
           "| config | " + " | ".join(METRICS) + " |", "|---|" + "---|" * len(METRICS)]
    for r in results:
        out.append(f"| {r['tokenizer']} | " + " | ".join(f"{r['overall'][m]:.3f}" for m in METRICS) + " |")
    out += ["", "## By category", ""]
    for r in results:
        out += [f"### {r['tokenizer']}", "", "| category | n | " + " | ".join(METRICS) + " |", "|---|---|" + "---|" * len(METRICS)]
        for c, v in r["by_category"].items():
            out.append(f"| {c} | {v['n']} | " + " | ".join(f"{v[m]:.3f}" for m in METRICS) + " |")
        out.append("")
    return "\n".join(out)


def check_thresholds(result: dict, path: Path) -> list[str]:
    th = json.loads(path.read_text())
    return [f"{m}: {result['overall'][m]:.3f} < min {v}" for m, v in th["min"].items() if result["overall"][m] < v]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m ai.erp_assistant.eval")
    ap.add_argument("--db", help="existing demo DB (default: build a fresh one in a temp dir)")
    ap.add_argument("--k", type=int, default=3, help="docs passed to the answerer")
    ap.add_argument("--out", default=str(HERE / "results"))
    ap.add_argument("--tokenizers", nargs="+", default=["baseline", "improved"])
    ap.add_argument("--thresholds", help="JSON with {'min': {...}}; applied to the LAST tokenizer; exit 1 on failure")
    ap.add_argument("--llm", action="store_true", help="use Gemini if GEMINI_API_KEY is set (never required)")
    a = ap.parse_args(argv)

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(a.db) if a.db else build_demo_db(Path(tmp) / "fake_demo.db")
        docs, golden = build_documents(db), build_golden(db)
    answerer = make_answerer(a.llm)
    results = [evaluate(docs, golden, t, a.k, answerer) for t in a.tokenizers]
    print(f"{len(docs)} documents, {len(golden)} golden questions, answerer={answerer.name}\n")
    print(table(results))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(
        {"answerer": answerer.name, "n_docs": len(docs), "results": results}, indent=1, sort_keys=True) + "\n")
    (out / "results.md").write_text(markdown(results, answerer.name, len(docs)) + "\n")
    (out / "golden.json").write_text(json.dumps([q.to_dict() for q in golden], indent=1) + "\n")
    print(f"\nwrote {out}/results.json, results.md, golden.json")
    if a.thresholds:
        fails = check_thresholds(results[-1], Path(a.thresholds))
        if fails:
            print("THRESHOLD FAILURES:\n  " + "\n  ".join(fails))
            return 1
        print("thresholds OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
