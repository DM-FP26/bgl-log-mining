"""Inference pipeline and app pages on committed artifacts only."""
import json

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

from bgllog.infer import UNSEEN, analyze, load_artifacts, make_windows, match_patterns, parse_lines, to_event_ids
from bgllog.io import REPO_ROOT


@pytest.fixture(scope="module")
def artifacts():
    return load_artifacts()


@pytest.fixture(scope="module")
def samples():
    return json.loads((REPO_ROOT / "artifacts" / "demo_samples.json").read_text(encoding="utf-8"))["samples"]


def test_make_windows_drops_partial_tail():
    assert make_windows(np.arange(35), 20, 10).shape == (2, 20)
    assert make_windows(np.arange(5), 20, 10).shape == (0, 20)


def test_demo_samples_match_offline_pipeline(artifacts, samples):
    assert len(samples) >= 8
    assert {s["has_alert"] for s in samples} == {True, False}
    for sample in samples:
        result = analyze("\n".join(sample["lines"]), artifacts)
        assert result["tokens"].tolist() == sample["tokens"]
        assert result["windows"][0]["cluster"] == sample["cluster"]


def test_inference_never_learns(artifacts, samples):
    before = len(artifacts.miner.drain.clusters)
    rows = parse_lines(samples[0]["lines"][0].rsplit(" ", 1)[0] + " zzz qqq totally new message shape here")
    assert to_event_ids(rows, artifacts.miner)[0] == UNSEEN
    assert len(artifacts.miner.drain.clusters) == before


@pytest.mark.parametrize("text, message", [("hello\nworld", "Format tidak dikenali"), ("", "terlalu sedikit")])
def test_bad_input_gives_clear_error(artifacts, text, message):
    with pytest.raises(ValueError, match=message):
        analyze(text, artifacts)


def test_short_and_long_input(artifacts, samples):
    with pytest.raises(ValueError, match="terlalu sedikit"):
        analyze("\n".join(samples[0]["lines"][:5]), artifacts)
    result = analyze("\n".join(samples[0]["lines"] + samples[1]["lines"][:15] + ["garbage"]), artifacts)
    assert len(result["windows"]) == 2 and result["n_unused_tail"] == 5 and result["n_rejected"] == 1


def test_match_patterns_uses_rule_items(artifacts):
    items = np.array([int(v) for v in str(artifacts.rules["antecedent_event_ids"].iloc[0]).split()])
    rules, _ = match_patterns(items, artifacts)
    assert artifacts.rules.index[0] in rules.index


@pytest.mark.parametrize("page", range(6))
def test_every_app_page_renders(page):
    app = AppTest.from_file(str(REPO_ROOT / "app" / "streamlit_app.py"), default_timeout=90)
    app.query_params["page"] = str(page)
    app.run()
    assert not app.exception
    assert not app.error
