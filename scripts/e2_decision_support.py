#!/usr/bin/env python3
"""E2 decision support: concrete split and vocabulary numbers.

E1 measured drift and gaps, but E2 needs the actual sizes of the proposed
splits and how much vocabulary would be unknown in validation and test.
Reads the E1 frame; writes two tables under reports/tables/.

Nothing here is a decision. It only replaces hand-waving in the E2 table.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data" / "interim"
TABLES = ROOT / "reports" / "tables"
HOUR_US = 3_600_000_000


def snap_to_gap(ts_sorted: np.ndarray, target: float) -> int:
    """Index of the event that starts after the gap nearest to the target quantile."""
    gaps = np.diff(ts_sorted)
    candidates = np.flatnonzero(gaps >= HOUR_US) + 1
    if candidates.size == 0:
        return int(len(ts_sorted) * target)
    desired = int(len(ts_sorted) * target)
    return int(candidates[np.argmin(np.abs(candidates - desired))])


def main() -> int:
    events = pd.read_parquet(INTERIM / "e1_events.parquet")
    ts = events["ts_us"].to_numpy()
    order = np.argsort(ts, kind="stable")
    sorted_ts = ts[order]

    train_end = snap_to_gap(sorted_ts, 0.70)
    val_end = snap_to_gap(sorted_ts, 0.85)
    boundaries = [sorted_ts[0], sorted_ts[train_end], sorted_ts[val_end], sorted_ts[-1] + 1]

    names = ["train", "validation", "test"]
    masks = [(ts >= boundaries[i]) & (ts < boundaries[i + 1]) for i in range(3)]
    train_ids = set(events.loc[masks[0], "template"].unique())

    split_rows = []
    for name, mask in zip(names, masks):
        subset = events.loc[mask]
        split_rows.append({
            "split": name,
            "first": str(pd.to_datetime(subset["ts_us"].min(), unit="us")),
            "last": str(pd.to_datetime(subset["ts_us"].max(), unit="us")),
            "days": round((subset["ts_us"].max() - subset["ts_us"].min()) / 86_400_000_000, 1),
            "events": len(subset),
            "alerts": int(subset["alert"].sum()),
            "alert_rate": round(float(subset["alert"].mean()), 4),
            "distinct_templates": int(subset["template"].nunique()),
        })
    splits = pd.DataFrame(split_rows)
    splits.to_csv(TABLES / "e2_split_candidates.csv", index=False)

    train_counts = events.loc[masks[0], "template"].value_counts()
    rows = []
    for min_count in (1, 5, 10, 20):
        vocab = set(train_counts[train_counts >= min_count].index)
        row = {"min_train_count": min_count, "vocab_size": len(vocab)}
        for name, mask in zip(names[1:], masks[1:]):
            subset = events.loc[mask]
            seen = subset["template"].isin(train_ids).mean()
            kept = subset["template"].isin(vocab).mean()
            row[f"{name}_unknown_share"] = round(float(1 - seen), 4)
            row[f"{name}_mapped_to_unk_share"] = round(float(1 - kept), 4)
            row[f"{name}_events"] = len(subset)
        rows.append(row)
    coverage = pd.DataFrame(rows)
    coverage.to_csv(TABLES / "e2_vocab_coverage.csv", index=False)

    print(splits.to_string(index=False))
    print()
    print(coverage.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
