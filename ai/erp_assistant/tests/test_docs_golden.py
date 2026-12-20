import sqlite3

from ai.erp_assistant.build_db import build_demo_db
from ai.erp_assistant.docs import build_documents, money
from ai.erp_assistant.golden import build_golden


def test_doc_ids_unique_and_kinds_present(docs):
    ids = [d.id for d in docs]
    assert len(ids) == len(set(ids))
    assert {d.kind for d in docs} >= {"shift", "tank", "credit", "payroll_month", "payroll_line", "summary"}
    assert all(d.text.strip() for d in docs)


def test_shift_doc_matches_raw_sql(db, docs):
    con = sqlite3.connect(db)
    iso, litres = con.execute(
        "select sh.shift_date, round(sum(s.quantity),2) from sales s join shifts sh on sh.id=s.shift_id"
        " where s.status='completed' group by sh.shift_date order by sh.shift_date limit 1").fetchone()
    doc = next(d for d in docs if d.id == f"shift:{iso}")
    assert f"Total litres sold: {money(litres)}" in doc.text


def test_tank_variance_is_expected_minus_recorded(docs):
    for d in (d for d in docs if d.kind == "tank"):
        vals = {l.split(": ")[0]: float(l.split(": ")[1].replace(",", "")) for l in d.text.split("\n")[1:]}
        assert abs(vals["Current recorded stock litres"] - vals["Expected stock litres"] - vals["Stock variance litres"]) < 0.011


def test_golden_size_ids_and_truth_in_gold_docs(golden, docs):
    assert 40 <= len(golden) <= 60
    by_id = {d.id: d for d in docs}
    assert len({q.id for q in golden}) == len(golden)
    for q in golden:
        assert q.gold_docs and all(g in by_id for g in q.gold_docs)
        text = "\n".join(by_id[g].text for g in q.gold_docs).replace(",", "")
        assert q.truth.replace(",", "") in text, q


def test_golden_and_docs_deterministic_across_fresh_seedings(tmp_path, golden, docs):
    db2 = build_demo_db(tmp_path / "again.db")
    assert [q.to_dict() for q in build_golden(db2)] == [q.to_dict() for q in golden]
    assert [(d.id, d.text) for d in build_documents(db2)] == [(d.id, d.text) for d in docs]
