"""S07 helpers: results.json schema check, anomaly scores and cluster error analysis."""
from __future__ import annotations

import math
from typing import Any, Iterator

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

REQUIRED_KEYS: dict[str, tuple[str, ...]] = {
    "dataset": ("n_lines", "n_alert_lines", "alert_line_ratio", "n_templates", "n_windows",
                "n_windows_with_alert", "window_size", "window_step", "split_sizes"),
    "dirty_data": ("malformed_lines", "empty_content", "non_utf8_lines", "duplicate_line_ratio",
                   "timestamp_out_of_order"),
    "dl": ("lstm", "gru", "baselines"),
    "dl.baselines": ("bigram_top1", "most_frequent_top1"),
    "patterns": ("n_itemsets", "n_rules", "top_rules", "top_seq_patterns"),
    "sanity": ("shuffled_label_nmi", "chance_baselines", "seeds_checked"),
    "env": ("python", "torch", "cuda", "gpu_name", "platform"),
}
CLUSTERING_ROW_KEYS = ("representation", "algorithm", "k", "silhouette", "davies_bouldin",
                       "calinski_harabasz", "nmi_alert_tag", "ari_alert_tag", "homogeneity_alert_tag",
                       "completeness_alert_tag", "split")


def _walk(node: Any, path: str) -> Iterator[tuple[str, Any]]:
    if isinstance(node, dict):
        for key, value in node.items():
            yield from _walk(value, f"{path}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _walk(value, f"{path}[{index}]")
    else:
        yield path, node


def check_results_schema(results: dict) -> list[str]:
    """Return a list of contract violations (empty when ``results`` is valid)."""
    problems = []
    for section, keys in REQUIRED_KEYS.items():
        node: Any = results
        for part in section.split("."):
            node = node.get(part) if isinstance(node, dict) else None
        if not isinstance(node, dict):
            problems.append(f"missing section {section}")
            continue
        problems.extend(f"missing key {section}.{key}" for key in keys if key not in node)
    rows = results.get("clustering")
    if not isinstance(rows, list) or not rows:
        problems.append("clustering must be a non-empty list")
    else:
        for index, row in enumerate(rows):
            problems.extend(f"missing key clustering[{index}].{key}"
                            for key in CLUSTERING_ROW_KEYS if key not in row)
    problems.extend(f"non-finite number at {path}" for path, value in _walk(results, "results")
                    if isinstance(value, float) and not math.isfinite(value))
    return problems


def anomaly_scores(score: np.ndarray, has_alert: np.ndarray) -> dict[str, float]:
    """AUROC and average precision of ``score`` for detecting alert windows."""
    y = np.asarray(has_alert, dtype=bool)
    return {
        "auroc": float(roc_auc_score(y, score)),
        "average_precision": float(average_precision_score(y, score)),
        "base_rate": float(y.mean()),
        "n_windows": int(len(y)),
        "n_alert_windows": int(y.sum()),
        "median_score_alert": float(np.median(score[y])),
        "median_score_normal": float(np.median(score[~y])),
    }


def tag_separation(clusters: np.ndarray, alert_tag: np.ndarray) -> pd.DataFrame:
    """Per alert tag: how concentrated it is in one cluster and how pure that cluster is.

    ``recall`` is the share of the tag inside its main cluster, ``precision`` the share of that cluster
    carrying the tag; ``f1`` combines them, so a tag is well separated only when both are high.
    """
    table = pd.crosstab(pd.Series(alert_tag, name="tag"), pd.Series(clusters, name="cluster"))
    cluster_sizes = table.sum(axis=0)
    rows = []
    for tag, counts in table.iterrows():
        if tag == "NONE":
            continue
        f1 = 2 * counts / (counts.sum() + cluster_sizes)
        best = f1.idxmax()
        rows.append({
            "alert_tag": tag, "n_windows": int(counts.sum()), "best_cluster": int(best),
            "recall": float(counts[best] / counts.sum()),
            "precision": float(counts[best] / cluster_sizes[best]), "f1": float(f1[best]),
        })
    return pd.DataFrame(rows).sort_values(["f1", "n_windows"], ascending=False).reset_index(drop=True)
