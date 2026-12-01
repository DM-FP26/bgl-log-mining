"""The committed results.json must satisfy the contract in docs/03 section 5."""
import json

from bgllog.io import REPO_ROOT
from bgllog.schema import check_results_schema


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
