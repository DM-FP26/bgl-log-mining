"""Fixed-length event windows (E2 rows 4-5): 30 events, step = size."""

from __future__ import annotations

import numpy as np
import pandas as pd

WINDOW_SIZE = 30
WINDOW_STEP = 30


def window_count(n_events: int, size: int = WINDOW_SIZE, step: int = WINDOW_STEP) -> int:
    if n_events < size:
        return 0
    return 1 + (n_events - size) // step


def build_windows(ids: np.ndarray, alert: np.ndarray, ts_us: np.ndarray,
                  split_name: str, size: int = WINDOW_SIZE,
                  step: int = WINDOW_STEP) -> tuple[np.ndarray, pd.DataFrame]:
    """Windows never cross a split: the caller passes one split's events."""
    n = len(ids)
    count = window_count(n, size, step)
    if count == 0:
        empty_meta = pd.DataFrame(columns=["split", "start_ts_us", "end_ts_us",
                                           "alert_count", "label"])
        return np.empty((0, size), dtype=np.int32), empty_meta

    starts = np.arange(count) * step
    offsets = np.arange(size)
    index = starts[:, None] + offsets[None, :]
    windows = ids[index].astype(np.int32)
    alert_counts = alert[index].sum(axis=1).astype(np.int16)
    meta = pd.DataFrame({
        "split": split_name,
        "start_ts_us": ts_us[starts],
        "end_ts_us": ts_us[starts + size - 1],
        "alert_count": alert_counts,
        "label": alert_counts > 0,
    })
    return windows, meta
