# ERP RAG assistant + golden-set evaluation harness

A small, **offline** retrieval-augmented question answerer over the Petrol Pump ERP's **FAKE seeded demo data**,
plus a harness that measures it. It does not touch the app code; everything lives in `ai/erp_assistant/`.

```
python -m ai.erp_assistant.eval            # needs: SQLAlchemy, alembic, pydantic-settings (the seeder's imports)
python -m pytest ai -q
```

## Pipeline
1. `seed_frozen.py` / `build_db.py` - runs the repo's own `scripts/seed_demo_data.py` with the clock frozen to
   2026-12-01 (so output is identical on every run; the seeder is not modified), then adds two fake payroll runs
   (2026-10, 2026-11) because the seeder creates none. Fixed RNG seeds throughout.
2. `docs.py` - rows -> 94 text documents with stable ids built from business keys (not DB uuids):
   `shift:<date>` (71 daily shift summaries), `tank:<code>` (stock/variance notes), `credit:<customer>` (balances),
   `payroll:<YYYY-MM>` and `payroll:<YYYY-MM>:<emp code>`, plus `summary:tanks` / `summary:credit`.
3. `retriever.py` - own BM25 (k1=1.5, b=0.75). Two tokenizers: `baseline` (plain alphanumeric split) and
   `improved` (every spelling of a date/month collapses to one token, plus stopwords removed).
4. `answerer.py` - `ExtractiveAnswerer` (deterministic: picks the `Label: value` line whose label best matches the
   question). `GeminiAnswerer` is used only with `--llm` **and** `GEMINI_API_KEY`; never required, never run in CI,
   **untested** (no key was available when this was written).
5. `golden.py` - 53 questions. Question *templates* are hand-written; the **truth and the supporting doc ids are
   computed from the DB by code** (the same aggregate functions `docs.py` renders from). A test asserts each truth
   string occurs in its gold doc. Date phrasing is varied (ISO, "14 November 2026", "14 Nov 2026", "November 14, 2026").
6. `metrics.py` - recall@k (fraction of gold docs in top k), MRR, answer exactness (numbers within 0.005, entities
   case-insensitive), faithfulness (share of numbers/capitalised entities in the answer that appear verbatim in the
   retrieved context).
7. `eval.py` - prints a table, writes `results/results.json`, `results.md`, `golden.json`; `--thresholds` makes it a gate.

## Measured results (53 questions, k=3 docs given to the answerer)
| config | recall@1 | recall@3 | recall@5 | MRR | exact | faithfulness |
|---|---|---|---|---|---|---|
| baseline tokenizer | 0.641 | 0.924 | 0.962 | 0.781 | 0.660 | 1.000 |
| + date canonicalisation & stopwords | 0.943 | 1.000 | 1.000 | 0.972 | 0.924 | 1.000 |

The improvement step: with plain tokenization `2026-11-14` becomes `2026`,`11`,`14`, which match dozens of
unrelated shift docs, and "Nov 14, 2026" does not match "14 November 2026" at all. Canonicalising dates to one token
(on docs and queries alike) fixes most of that. Full per-category tables: `results/results.md`.

## Honest caveats
- Faithfulness is ~1.0 **by construction** for the extractive answerer (it copies from context). It only becomes an
  informative number with a generative answerer; the unit test shows it does flag invented values.
- The remaining 4 wrong answers (`shift_tender`, e.g. "sold by cash") are an *answerer* weakness: the label "sold"
  also appears in the per-fuel lines and the overlap heuristic picks the wrong line. Not tuned away on purpose.
- Small corpus (94 docs), template questions, synthetic data: numbers say the harness works and a change is
  measurable; they do not predict quality on a real pump's data or on free-form questions.
- Power fuel never sells in the seed data, so Power questions are not generated.

## CI
`.github/workflows/rag-eval.yml` runs the unit tests and the eval on PRs touching `ai/**` (or the seeder/models).
`thresholds.json` = measured `improved` result minus ~0.05. Raise it deliberately when quality genuinely improves.
