"""The committed results.json must satisfy the contract in docs/03 section 5."""
import json

import numpy as np

from bgllog.evaluation import anomaly_scores, check_results_schema, tag_separation
from bgllog.io import REPO_ROOT


def _results() -> dict:
    return json.loads((REPO_ROOT / "reports" / "results.json").read_text(encoding="utf-8"))


def test_results_schema_is_complete_and_finite():
    assert check_results_schema(_results()) == []


def test_schema_check_catches_missing_and_non_finite():
    results = _results()
    del results["dataset"]["n_lines"]
    results["env"]["extra"] = float("nan")
    problems = check_results_schema(results)
    assert "missing key dataset.n_lines" in problems
    assert any("non-finite" in problem for problem in problems)


def test_anomaly_scores_perfect_ranking():
    scores = anomaly_scores(np.array([0.1, 0.2, 0.8, 0.9]), np.array([False, False, True, True]))
    assert scores["auroc"] == 1.0 and scores["average_precision"] == 1.0


def test_tag_separation_perfect_cluster():
    table = tag_separation(np.array([0, 0, 1, 1]), np.array(["A", "A", "NONE", "NONE"]))
    assert table.loc[0, "f1"] == 1.0
