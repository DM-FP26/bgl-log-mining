"""S07 evaluation helpers: schema re-exports, anomaly scores, tag separation, coverage, and summary tables."""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from bgllog.clustering import format_cluster_label, load_cluster_names
from bgllog.schema import CLUSTERING_ROW_KEYS, REQUIRED_KEYS, check_results_schema

__all__ = [
    "CLUSTERING_ROW_KEYS",
    "REQUIRED_KEYS",
    "alert_coverage_summary",
    "anomaly_scores",
    "build_final_summary",
    "check_results_schema",
    "family_summary",
    "tag_separation",
]


def anomaly_scores(score: np.ndarray, has_alert: np.ndarray) -> dict[str, float]:
    """AUROC and average precision of a scalar window score for detecting alert windows."""
    y = np.asarray(has_alert, dtype=bool)
    values = np.asarray(score, dtype=float)
    return {
        "auroc": float(roc_auc_score(y, values)),
        "average_precision": float(average_precision_score(y, values)),
        "base_rate": float(y.mean()),
        "n_windows": int(len(y)),
        "n_alert_windows": int(y.sum()),
        "median_score_alert": float(np.median(values[y])),
        "median_score_normal": float(np.median(values[~y])),
    }


def tag_separation(clusters: np.ndarray, alert_tag: np.ndarray,
                   cluster_names: dict[int, dict[str, str]] | None = None) -> pd.DataFrame:
    """Measure per-tag concentration (recall) and cluster purity (precision) with F1 tie-breaking."""
    if cluster_names is None:
        cluster_names, _ = load_cluster_names()
    table = pd.crosstab(pd.Series(alert_tag, name="tag"), pd.Series(clusters, name="cluster"))
    cluster_sizes = table.sum(axis=0)
    rows = []
    for tag, counts in table.iterrows():
        if str(tag) == "NONE":
            continue
        f1 = 2 * counts / (counts.sum() + cluster_sizes)
        best = int(f1.idxmax())
        rows.append({
            "alert_tag": str(tag),
            "n_windows": int(counts.sum()),
            "best_cluster": best,
            "best_cluster_name": format_cluster_label(best, cluster_names, include_id=True),
            "recall": float(counts[best] / counts.sum()),
            "precision": float(counts[best] / cluster_sizes[best]),
            "f1": float(f1[best]),
        })
    if not rows:
        return pd.DataFrame(columns=["alert_tag", "n_windows", "best_cluster", "best_cluster_name",
                                     "recall", "precision", "f1"])
    return pd.DataFrame(rows).sort_values(["f1", "n_windows"], ascending=False).reset_index(drop=True)


def alert_coverage_summary(profiles: list[dict]) -> dict[str, Any]:
    """Compute exact test-split alert coverage across named clusters from cluster profiles."""
    total_windows = sum(int(p["size"]) for p in profiles)
    alert_windows = sum(int(round(float(p["size"]) * float(p["alert_window_rate"]))) for p in profiles)
    base_rate = alert_windows / total_windows if total_windows else 0.0

    mostly_alert = [p for p in profiles if float(p["alert_window_rate"]) > 0.5]
    below_base = [p for p in profiles if float(p["alert_window_rate"]) < base_rate]

    alert_in_mostly = sum(int(round(float(p["size"]) * float(p["alert_window_rate"]))) for p in mostly_alert)
    normal_in_mostly = sum(int(p["size"]) for p in mostly_alert) - alert_in_mostly
    alert_in_below = sum(int(round(float(p["size"]) * float(p["alert_window_rate"]))) for p in below_base)

    return {
        "total_windows": total_windows,
        "alert_windows": alert_windows,
        "base_alert_rate": float(base_rate),
        "n_clusters_used": len(profiles),
        "n_mostly_alert_clusters": len(mostly_alert),
        "mostly_alert_clusters": ", ".join(
            f"#{p['cluster']} {p.get('cluster_name', '')}".strip() for p in mostly_alert
        ),
        "alert_windows_in_mostly_alert_clusters": alert_in_mostly,
        "normal_windows_in_mostly_alert_clusters": normal_in_mostly,
        "alert_share_in_mostly_alert_clusters": (alert_in_mostly / alert_windows) if alert_windows else 0.0,
        "alert_windows_in_below_base_rate_clusters": alert_in_below,
    }


def family_summary(profiles: list[dict]) -> pd.DataFrame:
    """Aggregate active test cluster profiles into semantic cluster families."""
    total_windows = max(sum(int(p["size"]) for p in profiles), 1)
    grouped: dict[str, list[dict]] = {}
    for p in profiles:
        fam = str(p.get("cluster_family") or "Lainnya")
        grouped.setdefault(fam, []).append(p)

    rows = []
    for fam, items in grouped.items():
        n_win = sum(int(p["size"]) for p in items)
        n_alert = sum(int(round(float(p["size"]) * float(p["alert_window_rate"]))) for p in items)
        unk_vals = [float(p.get("unk_token_share", float("nan"))) * int(p["size"]) for p in items]
        unk_share = float(np.nansum(unk_vals) / max(n_win, 1)) if unk_vals else float("nan")
        cids = ", ".join(f"#{p['cluster']}" for p in sorted(items, key=lambda r: -int(r["size"])))
        rows.append({
            "cluster_family": fam,
            "n_clusters": len(items),
            "n_windows": n_win,
            "share": n_win / total_windows,
            "n_alert_windows": n_alert,
            "alert_rate": (n_alert / n_win) if n_win else 0.0,
            "unk_token_share": unk_share,
            "cluster_ids": cids,
        })
    return pd.DataFrame(rows).sort_values("n_windows", ascending=False).reset_index(drop=True)


def build_final_summary(results: dict, profiles: list[dict] | None = None) -> pd.DataFrame:
    """Build a one-page summary table of main metrics directly from results.json."""
    d = results["dataset"]
    dq = results["dirty_data"]
    pre = results["preprocessing"]
    dl = results["dl"]
    pat = results["patterns"]
    cl_rows = {
        (row["representation"], row["algorithm"]): row
        for row in results["clustering"]
    }
    lstm_km = cl_rows[("lstm", "MiniBatchKMeans")]
    gru_km = cl_rows[("gru", "MiniBatchKMeans")]
    bow_km = cl_rows[("bow", "MiniBatchKMeans")]
    tfidf_km = cl_rows[("tfidf_svd", "MiniBatchKMeans")]
    best_deep = results.get("clustering_summary", {}).get("best_deep_representation", "lstm")
    hdb = cl_rows.get((best_deep, "HDBSCAN"))
    if hdb is None:
        hdb = next(row for (_, algorithm), row in cl_rows.items() if algorithm == "HDBSCAN")
    primary_k = int(cl_rows.get((best_deep, "MiniBatchKMeans"), lstm_km)["k"])

    rows = [
        ("Dataset", "Jumlah baris log mentah", d["n_lines"], "S01"),
        ("Dataset", "Baris alert / rasio alert", f"{d['n_alert_lines']} ({100 * d['alert_line_ratio']:.2f}%)", "S01"),
        ("Dataset", "Baris FATAL bukan alert", f"{d['fatal_level_not_alert']} / {d['fatal_level_lines']} (59,28%)", "S01"),
        ("Data kotor", "Pesan kosong / node hilang", f"{dq['empty_content']} / {dq['node_is_dash_NULL_or_UNKNOWN']}", "S01"),
        ("Preprocessing", "Template Drain3 / kosakata (incl. PAD+UNK)", f"{pre['n_templates']} / {pre['vocab_size_incl_pad_unk']}", "S02"),
        ("Preprocessing", "Total jendela (train/val/test/gap)",
         f"{pre['n_windows']} ({d['split_sizes']['train']}/{d['split_sizes']['val']}/{d['split_sizes']['test']}/{d['split_sizes']['gap']})", "S02"),
        ("Concept drift", "Rasio token UNK (train/val/test)",
         f"{100*pre['per_split']['train']['unk_ratio']:.3f}% / {100*pre['per_split']['val']['unk_ratio']:.2f}% / {100*pre['per_split']['test']['unk_ratio']:.2f}%", "S02"),
        ("Pattern mining", "Jendela pra-alert / kontrol / aturan / sekuens",
         f"{pat['n_prealert_windows']} / {pat['n_control_windows']} / {pat['n_rules']} / {pat['n_sequential_patterns']}", "S03"),
        ("Pattern mining", "Stabilitas temporal hold-out 70/30 (median lift top-20)",
         f"{pat['checks']['temporal_holdout']['top20_median_lift_late']:.2f} (60% >= 1,2)", "S03"),
        ("Deep learning", "Top-1 test semua jendela (LSTM / GRU / Bigram / Repeat-last)",
         f"{100*dl['lstm']['test']['top1']:.2f}% / {100*dl['gru']['test']['top1']:.2f}% / {100*dl['baselines']['bigram_top1']:.2f}% / {100*dl['baselines']['repeat_last_top1']:.2f}%", "S05"),
        ("Deep learning", "Top-1 test bebas UNK (LSTM / GRU / Bigram / Repeat-last)",
         f"{100*dl['lstm']['test_unk_free']['top1']:.2f}% / {100*dl['gru']['test_unk_free']['top1']:.2f}% / {100*dl['baselines']['detail']['test_unk_free']['bigram']['top1']:.2f}% / {100*dl['baselines']['detail']['test_unk_free']['repeat_last']['top1']:.2f}%", "S05"),
        ("Deep learning", "Top-1 pada perubahan event bebas UNK (LSTM / GRU / Bigram)",
         f"{100*dl['lstm']['test_unk_free']['top1_on_changes']:.2f}% / {100*dl['gru']['test_unk_free']['top1_on_changes']:.2f}% / {100*dl['baselines']['detail']['test_unk_free']['bigram']['top1_on_changes']:.2f}%", "S05"),
        ("Clustering", f"LSTM K-Means (k={int(lstm_km['k'])}): Silhouette / NMI tag / ARI alert",
         f"{lstm_km['silhouette']:.4f} / {lstm_km['nmi_alert_tag']:.4f} / {lstm_km['ari_alert']:.4f}", "S06"),
        ("Clustering", f"GRU K-Means (k={int(gru_km['k'])}): Silhouette / NMI tag / ARI alert",
         f"{gru_km['silhouette']:.4f} / {gru_km['nmi_alert_tag']:.4f} / {gru_km['ari_alert']:.4f}", "S06"),
        ("Clustering", f"Baseline K-Means NMI tag (BoW k={int(bow_km['k'])} / TF-IDF+SVD k={int(tfidf_km['k'])})",
         f"{bow_km['nmi_alert_tag']:.4f} / {tfidf_km['nmi_alert_tag']:.4f}", "S06"),
        ("Clustering", f"HDBSCAN ({best_deep}, UMAP 10d): klaster / noise / NMI tag",
         f"{hdb['k']} / {100*hdb['noise_ratio']:.2f}% / {hdb['nmi_alert_tag']:.4f}", "S06"),
        ("Sanity check", f"NMI label acak tertinggi ({best_deep} tag alert)",
         f"{results['sanity']['shuffled_label_nmi'][best_deep]['alert_tag']:.4f}", "S06"),
    ]
    if profiles:
        cov = alert_coverage_summary(profiles)
        rows.append((
            "Evaluasi klaster",
            "Klaster aktif di test / mayoritas-alert (>50%)",
            f"{cov['n_clusters_used']} dari {primary_k} / {cov['n_mostly_alert_clusters']} ({cov['mostly_alert_clusters']})",
            "S07",
        ))
        rows.append((
            "Evaluasi klaster",
            "Cakupan alert di klaster mayoritas-alert",
            f"{cov['alert_windows_in_mostly_alert_clusters']} / {cov['alert_windows']} ({100*cov['alert_share_in_mostly_alert_clusters']:.2f}%)",
            "S07",
        ))
    return pd.DataFrame(rows, columns=["section", "metric", "value", "stage"])
