import json

from ai.erp_assistant import eval as ev


def test_eval_cli_writes_outputs_and_passes_committed_thresholds(db, tmp_path, capsys):
    rc = ev.main(["--db", str(db), "--out", str(tmp_path), "--thresholds", str(ev.HERE / "thresholds.json")])
    assert rc == 0
    res = json.loads((tmp_path / "results.json").read_text())
    base, imp = (r["overall"] for r in res["results"])
    assert imp["mrr"] > base["mrr"] and imp["exact"] > base["exact"]  # the documented improvement holds
    assert (tmp_path / "results.md").exists() and "recall@5" in capsys.readouterr().out


def test_threshold_failure_returns_nonzero(db, tmp_path):
    th = tmp_path / "th.json"
    th.write_text(json.dumps({"min": {"exact": 1.01}}))
    assert ev.main(["--db", str(db), "--out", str(tmp_path), "--thresholds", str(th)]) == 1
