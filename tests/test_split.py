import numpy as np

from bgllog.split import assign_splits, snap_boundaries

HOUR = 3_600_000_000


def test_boundaries_snap_to_a_quiet_gap():
    ts = np.arange(100, dtype=np.int64) * 1_000_000
    # insert two one-hour silences near the requested quantiles
    ts[70:] += HOUR
    ts[85:] += HOUR
    boundaries = snap_boundaries(ts)
    gaps = [boundaries[i + 1] - ts[ts < boundaries[i + 1]].max() for i in range(2)]
    assert all(gap >= HOUR for gap in gaps)
    assert boundaries[0] == ts[0]


def test_splits_are_disjoint_and_ordered():
    ts = np.arange(100, dtype=np.int64) * 1_000_000
    ts[70:] += HOUR
    ts[85:] += HOUR
    boundaries = snap_boundaries(ts)
    split = assign_splits(ts, boundaries)
    assert set(split.tolist()) == {0, 1, 2}
    assert (split[:70] == 0).all()
    assert (split[70:85] == 1).all()
    assert (split[85:] == 2).all()


def test_no_timestamp_appears_in_two_splits():
    ts = np.arange(100, dtype=np.int64) * 1_000_000
    ts[70:] += HOUR
    ts[85:] += HOUR
    split = assign_splits(ts, snap_boundaries(ts))
    for i in range(3):
        for j in range(i + 1, 3):
            assert not set(ts[split == i]) & set(ts[split == j])
