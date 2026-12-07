"""Tests for named clusters and S07 evaluation helpers."""
import json

import numpy as np

from bgllog.clustering import enrich_cluster_profiles, format_cluster_label, load_cluster_names
from bgllog.evaluation import (alert_coverage_summary, anomaly_scores, build_final_summary,
                               family_summary, tag_separation)
from bgllog.io import REPO_ROOT


def test_cluster_names_cover_all_48_centroids():
    names, families = load_cluster_names()
    assert len(names) == 48
    for cid in range(48):
        entry = names[cid]
        assert entry["cluster_name"] and not entry["cluster_name"].isdigit()
        assert entry["cluster_family_key"] in families
    assert format_cluster_label(38, names) == "#38 Kernel dihentikan (kernel terminated)"


def test_cluster_profiles_and_families_on_committed_artifacts():
    profiles = json.loads((REPO_ROOT / "artifacts" / "clusters" / "cluster_profiles.json").read_text(encoding="utf-8"))
    assert len(profiles) == 23
    enriched = enrich_cluster_profiles(profiles)
    for row in enriched:
        assert row["cluster_name"]
        assert row["cluster_family"]
    cov = alert_coverage_summary(enriched)
    assert cov["total_windows"] == 71216
    assert cov["alert_windows"] == 6005
    assert cov["n_mostly_alert_clusters"] == 1
    fam = family_summary(enriched)
    assert fam["n_windows"].sum() == 71216


def test_evaluation_metrics_and_summary():
    scores = anomaly_scores(np.array([0.1, 0.2, 0.8, 0.9]), np.array([False, False, True, True]))
    assert scores["auroc"] == 1.0 and scores["average_precision"] == 1.0

    sep = tag_separation(np.array([38, 38, 30, 30]), np.array(["KERNTERM", "KERNTERM", "NONE", "NONE"]))
    assert sep.loc[0, "alert_tag"] == "KERNTERM"
    assert sep.loc[0, "f1"] == 1.0
    assert "#38" in sep.loc[0, "best_cluster_name"]

    results = json.loads((REPO_ROOT / "reports" / "results.json").read_text(encoding="utf-8"))
    profiles = json.loads((REPO_ROOT / "artifacts" / "clusters" / "cluster_profiles.json").read_text(encoding="utf-8"))
    summary = build_final_summary(results, profiles)
    assert not summary.empty
    assert (summary["stage"] == "S07").any()
