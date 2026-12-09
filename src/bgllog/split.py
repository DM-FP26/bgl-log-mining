"""Chronological split with a quiet gap (E2 row 6)."""

from __future__ import annotations

import numpy as np

DEFAULT_FRACTIONS = (0.70, 0.85)
DEFAULT_MIN_GAP_US = 3_600_000_000  # one hour


def snap_boundaries(ts_sorted: np.ndarray, fractions=DEFAULT_FRACTIONS,
                    min_gap_us: int = DEFAULT_MIN_GAP_US) -> list[int]:
    """Event timestamps where each split starts, snapped to a quiet gap.

    The boundary is placed at the first event after the gap of at least
    min_gap_us nearest to the requested event quantile.
    """
    gaps = np.diff(ts_sorted)
    candidates = np.flatnonzero(gaps >= min_gap_us) + 1
    boundaries = [int(ts_sorted[0])]
    for fraction in fractions:
        desired = int(len(ts_sorted) * fraction)
        if candidates.size:
            index = int(candidates[np.argmin(np.abs(candidates - desired))])
        else:
            index = min(desired, len(ts_sorted) - 1)
        boundaries.append(int(ts_sorted[index]))
    return boundaries


def assign_splits(ts: np.ndarray, boundaries: list[int]) -> np.ndarray:
    """0 = train, 1 = validation, 2 = test. Right-open, last split inclusive."""
    split = np.zeros(len(ts), dtype=np.int8)
    split[ts >= boundaries[1]] = 1
    split[ts >= boundaries[2]] = 2
    return split
