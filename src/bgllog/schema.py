"""The reports/results.json contract, checked by tests and by scripts that read it."""
from __future__ import annotations

import math
from typing import Any, Iterator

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
