import numpy as np

from bgllog.windowing import build_windows, window_count


def make_events(n):
    ids = np.arange(n, dtype=np.int32)
    alert = np.zeros(n, dtype=bool)
    alert[[5, 40]] = True
    ts = np.arange(n, dtype=np.int64) * 1_000_000
    return ids, alert, ts


def test_window_count_uses_full_windows_only():
    assert window_count(0) == 0
    assert window_count(29) == 0
    assert window_count(30) == 1
    assert window_count(60) == 2
    assert window_count(61) == 2


def test_windows_do_not_overlap():
    ids, alert, ts = make_events(90)
    windows, meta = build_windows(ids, alert, ts, "train")
    assert windows.shape == (3, 30)
    assert windows[0][0] == 0 and windows[0][-1] == 29
    assert windows[1][0] == 30 and windows[2][0] == 60


def test_labels_flag_windows_containing_an_alert():
    ids, alert, ts = make_events(90)
    _, meta = build_windows(ids, alert, ts, "train")
    assert meta["alert_count"].tolist() == [1, 1, 0]
    assert meta["label"].tolist() == [True, True, False]


def test_window_metadata_timestamps():
    ids, alert, ts = make_events(60)
    _, meta = build_windows(ids, alert, ts, "validation")
    assert meta["start_ts_us"].tolist() == [ts[0], ts[30]]
    assert meta["end_ts_us"].tolist() == [ts[29], ts[59]]
    assert set(meta["split"]) == {"validation"}
