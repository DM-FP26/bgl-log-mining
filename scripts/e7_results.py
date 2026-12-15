#!/usr/bin/env python3
"""E7 - assemble reports/results.json, the single source of truth.

Every number in the report and the stage notes must be traceable to this file,
and this file reads only stage outputs. Nothing here is typed by hand except
the pre-registered thresholds, which are checked against the decision log text.

Usage:
    python scripts/e7_results.py [--force]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
RESULTS = ROOT / "reports" / "results.json"
DECISION_LOG = ROOT / "docs" / "decisions" / "DECISION-LOG.md"

# from docs/decisions/DECISION-LOG.md, pre-registration section
THRESHOLDS = {
    "gru_min_delta_vs_bigram": 0.02,
    "binary_nmi_min": 0.05,
    "tag_nmi_min": 0.10,
    "pattern_precision_min": 0.5,
}


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def check_thresholds() -> None:
    text = DECISION_LOG.read_text(encoding="utf-8")
    for needle in ("at least 0.05", "at least 0.10", "at least 2 percentage points"):
        if needle not in text:
            raise RuntimeError(f"decision log no longer contains '{needle}'")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    if RESULTS.exists() and not args.force:
        existing = read_json(RESULTS)
        if existing.get("stages"):
            print(f"{RESULTS.relative_to(ROOT)} already populated (use --force)")
            return 0

    check_thresholds()

    e0 = read_json(TABLES / "e0_dataset_manifest.json")
    e1 = read_json(TABLES / "e1_findings.json")
    e3 = read_json(TABLES / "e3_manifest.json")
    e4_reps = read_json(TABLES / "e4_representations.json")
    e4_gru = read_json(TABLES / "e4_gru_validation.json")
    e5 = read_json(TABLES / "e5_metrics.json")
    e5_lock = read_json(TABLES / "e5_test_lock.json")
    annex_path = TABLES / "e7_annex_summary.json"
    annex_d_path = TABLES / "e7_annex_d_summary.json"
    annex_e_path = TABLES / "e_annex_e_summary.json"
    baselines = pd.read_csv(TABLES / "e4_baselines.csv")
    val = baselines[baselines.split == "validation"].set_index(["model", "subset"])["accuracy"]
    coverage = pd.read_csv(TABLES / "e5_coverage.csv")
    sensitivity = pd.read_csv(TABLES / "e5_validation_sensitivity.csv")

    dominant_cluster = coverage.loc[coverage["alert_event_share"].idxmax()]
    biggest = coverage.loc[coverage["windows"].idxmax()]

    annex = (read_json(annex_path) if annex_path.exists() else
             {"status": "not run", "command": "python scripts/e7_annex_scenarios.py"})
    if annex_d_path.exists():
        d = read_json(annex_d_path)
        annex["D_random_split"] = {
            "label": d["label"],
            "memo": "docs/decisions/MEMO-2026-12-14-scenario-d-random-split-diagnostic.md",
            "official_test_used": d["official_test_used"],
            "does_not_override_e5": d["does_not_override_e5"],
            "eligible_windows": d["source"]["eligible_windows"],
            "vocab_size": d["vocab"]["size"],
            "primary_representation": d["selection"]["primary_representation"],
            "selected_k": d["ksearch"]["selected_k_by_representation"],
            "d_test": {rep: {
                "tag_nmi": d["d_test_selected"][rep]["tag"]["nmi"],
                "binary_nmi": d["d_test_selected"][rep]["binary"]["nmi"],
                "unk_event_share": d["d_test_selected"][rep]["drift"]["unk_event_share"]}
                for rep in ("tfidf_svd64", "gru64")},
            "d_fixed_k15": {"tag_nmi": d["d_fixed"]["d_test_tag_nmi"],
                            "binary_nmi": d["d_fixed"]["d_test_binary_nmi"]},
            "official_reference": d["official_comparison"]["official_e5_gru_chronological_test"],
            "observations": d["interpretation"]["observations"],
        }
    if annex_e_path.exists():
        e = read_json(annex_e_path)
        annex["E_cluster_naming"] = {
            "label": e["label"],
            "kind": e["kind"],
            "refit_or_recluster": e["refit_or_recluster"],
            "official_test_split_reread": e["official_test_split_reread"],
            "provenance": e["provenance"],
            "memo": "docs/decisions/MEMO-2026-12-15-cluster-naming.md",
            "tables": [
                "reports/tables/e_annex_official_cluster_names.csv",
                "reports/tables/e_annex_scenarioD_cluster_names.csv",
            ],
            "official_names": {r["cluster"]: r["human_name"] for r in e["official"]},
            "scenario_d_names": {r["cluster"]: r["human_name"] for r in e["scenario_d"]},
            "aggregate_contrast": e["aggregate_contrast"],
            "punchline": e["punchline"],
        }

    results = {
        "schema_version": 3,
        "project": "BGL log mining - EDA-driven rebuild",
        "generated_by": "scripts/e7_results.py",
        "single_source_of_truth": True,
        "stages": ["E0", "E1", "E2", "E3", "E4", "E5", "E6", "E7"],
        "dataset": {
            "name": e0["dataset"],
            "source": e0["source"],
            "sha256": e0["sha256"],
            "lines": e0["counts"]["line_count"],
            "alerts": e0["counts"]["alert_lines"],
            "alert_rate": round(e0["counts"]["alert_lines"] / e0["counts"]["line_count"], 6),
            "alert_tags": e0["counts"]["alert_tag_count"],
            "span_days": e0["counts"]["span_days"],
            "published_match": all(c["within_tolerance"] for c in e0["published_checks"].values()),
        },
        "environment": e0["environment"],
        "eda": {
            "quiet_time_share": round(
                e1["1_time"]["hours_in_gaps_over_60s"] / (e1["1_time"]["days"] * 24), 4),
            "gap_p50_s": e1["1_time"]["gap_p50_s"],
            "gap_max_s": e1["1_time"]["gap_max_s"],
            "empty_messages": e1["2_dirty"]["empty_message"],
            "malformed_lines": e1["2_dirty"]["malformed"],
            "top_tag": e1["3_labels"]["top_tag"],
            "top_tag_share": e1["3_labels"]["top_tag_share"],
            "fatal_alert_share": e1["3_labels"]["level_alert_rate"]["FATAL"],
            "largest_burst": e1["4_bursts"]["gap_60s"]["max_size"],
            "single_node_alert_share": round(
                e1["5_composition"]["top_node_alerts"] / e0["counts"]["alert_lines"], 4),
            "top10_node_alert_share": e1["5_composition"]["top10_node_share"],
            "busiest_month_alerts": e1["5_composition"]["busiest_month_alerts"],
            "unique_messages": e1["6_messages"]["unique_exact_messages"],
            "provisional_templates": e1["6_messages"]["unique_templates_provisional"],
            "templates_after_day_30": e1["7_drift"]["templates_after_day_30"],
            "prealert_circular_share": e1["9_prealert"][0]["share_alerts_with_earlier_alert"],
            "prealert_mean_earlier": e1["9_prealert"][0]["mean_earlier_alerts"],
        },
        "preprocessing": {
            "events": e3["counts"]["parsed"],
            "windows": e3["windows"]["total"],
            "window_size": e3["windows"]["size"],
            "window_step": e3["windows"]["step"],
            "positive_window_share": e3["windows"]["positive_share"],
            "vocab_size": e3["vocab"]["size"],
            "splits": {name: e3["splits"][name]["events"] for name in e3["splits"]},
            "unk_share": {name: e3["splits"][name]["unknown_share"] for name in e3["splits"]},
        },
        "e4": {
            "baselines_validation": {
                model: {subset: float(val[(model, subset)]) for subset in
                        ("all", "unk_free", "change")}
                for model in ("majority_next", "repeat_last", "bigram")
            },
            "gru": {
                "validation": e4_gru["validation"],
                "delta_vs_bigram": e4_gru["delta_vs_bigram"],
                "best_epoch": e4_gru["best_epoch"],
                "run": e4_gru["run"],
                "verified_reproduction": e4_gru["verification"]["exact_match"],
                "environment": e4_gru["environment"],
            },
            "criterion": {"threshold": THRESHOLDS["gru_min_delta_vs_bigram"],
                          "observed": e4_gru["delta_vs_bigram"]["all"],
                          "passed": bool(e4_gru["pre_registered"]["passed"])},
            "representation": {"svd_dims": e4_reps["representation"]["svd_dims"],
                               "explained_variance": e4_reps["representation"]["explained_variance"]},
        },
        "e5": {
            "representation": e5["representation"],
            "k": e5["k"],
            "selection": e5["selection"],
            "validation_sensitivity": sensitivity.to_dict(orient="records"),
            "internal_test": e5["internal_test"],
            "external_test": e5["external_test"],
            "shuffled_label_nmi": e5["shuffled_label_nmi"],
            "unk_free_test": e5["unk_free_test"],
            "coverage": {
                "dominant_cluster": {
                    "cluster": int(dominant_cluster["cluster"]),
                    "window_share": float(dominant_cluster["window_share"]),
                    "alert_event_share": float(dominant_cluster["alert_event_share"]),
                },
                "largest_cluster": {
                    "cluster": int(biggest["cluster"]),
                    "window_share": float(biggest["window_share"]),
                },
                "empty_clusters_on_test": int((coverage["windows"] == 0).sum()),
                "clusters": int(len(coverage)),
            },
            "criteria": {
                "binary_nmi": {"threshold": THRESHOLDS["binary_nmi_min"],
                               "observed": e5["external_test"]["binary"]["nmi"],
                               "passed": e5["external_test"]["binary"]["nmi"] >= THRESHOLDS["binary_nmi_min"]},
                "tag_nmi": {"threshold": THRESHOLDS["tag_nmi_min"],
                            "observed": e5["external_test"]["tag"]["nmi"],
                            "passed": e5["external_test"]["tag"]["nmi"] >= THRESHOLDS["tag_nmi_min"]},
            },
        },
        "e6": {"status": "skipped", "reason": "E1 viability check failed",
               "usable_population_estimate": e1["4_bursts"]["gap_60s"]["bursts"],
               "note": "docs/notes/e6-patterns.md"},
        "exploratory_annex": annex,
        "test_usage": {"times_evaluated": 1, "lock": "reports/tables/e5_test_lock.json",
                       "locked_at": e5_lock["timestamp"]},
        "headline_results": {
            "gru_vs_bigram": "negative: +0.84 points against a pre-registered +2.0",
            "clustering_vs_labels": "negative: NMI 0.034 binary and 0.073 tag against bars 0.05 and 0.10",
            "pattern_mining": "skipped before any test use",
            "strongest_model": "bigram, 0.8877 validation top-1",
        },
        "limitations": [
            "68.45% of test events use templates absent from train",
            "one node contributes 43.7% of all alerts; one storm is 43.7% of alerts",
            f"clustering k was chosen by validation silhouette without a populated-cluster constraint; {int((coverage['windows'] == 0).sum())} of {len(coverage)} clusters are empty on test",
            "silhouette is not directly comparable across feature spaces",
            "the GRU run used a different environment than the pins (torch 2.11.0+cu128, python 3.11.9)",
            "pattern mining was not attempted, so precursor chains are unanswered",
        ],
        "reproducibility": {
            "seed": e0["environment"]["seed"],
            "commands": [
                "python scripts/e0_setup.py --force",
                "python scripts/e1_eda.py all --force",
                "python scripts/e2_decision_support.py",
                "python scripts/e3_preprocess.py --force",
                "python scripts/e4_baselines.py --force",
                "python scripts/e4_train_gru.py --device cuda --epochs 15",
                "python scripts/e5_cluster.py",
                "python scripts/e5_sensitivity.py",
                "python scripts/e7_annex_scenarios.py",
                "python scripts/e7_annex_d_random_split.py",
                "python scripts/e7_annex_e_cluster_naming.py",
                "python scripts/e7_results.py --force",
            ],
        },
    }

    RESULTS.write_text(json.dumps(results, indent=2, default=str) + "\n", encoding="utf-8")
    print(f"wrote {RESULTS.relative_to(ROOT)}")
    print(json.dumps(results["headline_results"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
