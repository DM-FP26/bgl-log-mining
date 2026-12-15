import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_results() -> dict:
    return json.loads((ROOT / "reports" / "results.json").read_text(encoding="utf-8"))


def test_results_json_is_populated():
    results = load_results()
    assert results["single_source_of_truth"] is True
    for section in ("dataset", "eda", "preprocessing", "e4", "e5", "e6", "test_usage"):
        assert results[section], f"{section} is empty"


def test_criteria_match_the_measured_numbers():
    results = load_results()
    assert results["e4"]["criterion"]["observed"] == results["e4"]["gru"]["delta_vs_bigram"]["all"]
    assert results["e5"]["criteria"]["binary_nmi"]["observed"] == results["e5"]["external_test"]["binary"]["nmi"]
    assert results["e5"]["criteria"]["tag_nmi"]["observed"] == results["e5"]["external_test"]["tag"]["nmi"]


def test_negative_results_are_recorded_as_negative():
    results = load_results()
    assert results["e4"]["criterion"]["passed"] is False
    assert results["e5"]["criteria"]["binary_nmi"]["passed"] is False
    assert results["e5"]["criteria"]["tag_nmi"]["passed"] is False
    assert results["e6"]["status"] == "skipped"


def test_test_split_is_used_once():
    results = load_results()
    assert results["test_usage"]["times_evaluated"] == 1
    assert (ROOT / results["test_usage"]["lock"]).exists()


def test_limitations_are_listed():
    results = load_results()
    assert len(results["limitations"]) >= 5


def test_exploratory_annex_is_labelled_and_test_free():
    results = load_results()
    annex = results["exploratory_annex"]
    assert annex.get("label") == "exploratory", "annex must be labelled exploratory"
    assert annex.get("test_read") is False, "annex must never read test"
    assert annex.get("changes_reported_config") is False, "annex may not steer the report"


def test_annex_d_is_a_labelled_diagnostic():
    results = load_results()
    d = results["exploratory_annex"].get("D_random_split")
    assert d is not None, "annex D missing from results.json"
    assert d["label"] == "exploratory"
    assert d["official_test_used"] is False
    assert d["does_not_override_e5"] is True


def test_annex_e_is_a_labelled_interpretation():
    results = load_results()
    e = results["exploratory_annex"].get("E_cluster_naming")
    assert e is not None, "annex E missing from results.json"
    assert e["label"] == "exploratory"
    assert e["refit_or_recluster"] is False
    assert e["official_test_split_reread"] is False
