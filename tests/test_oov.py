import numpy as np

from bgllog.oov import apply_backoff, backoff_map


def test_backoff_maps_to_the_textually_closest_known_template():
    templates = {
        1: "Kernel detected <NUM> integer alignment exceptions iar <HEX>, dear <HEX>",
        2: "generating core.<NUM>",
        3: "ciod: Error reading message prefix on CioStream socket to <IP>",
        7: "Kernel detected <NUM> integer alignment exceptions iar <HEX>, dear <HEX>)",
    }
    mapping, scores = backoff_map(templates, known=[1, 2, 3], unknown=[7])
    assert mapping[7] == 1
    assert scores[7] > 0.8


def test_backoff_finds_ciod_variant():
    templates = {
        10: "ciod: Error reading message prefix after <*> on CioStream socket to <IP>: <*>",
        11: "generating core.<NUM>",
        12: "total of <NUM> ddr error(s) detected and corrected",
    }
    unseen = {20: "ciod: Error reading message prefix on CioStream socket to <IP>, <*> <*> <*> <*>"}
    mapping, scores = backoff_map({**templates, **unseen}, known=[10, 11, 12], unknown=[20])
    assert mapping[20] == 10
    assert scores[20] > 0.5


def test_backoff_threshold_leaves_weak_matches_unmapped():
    templates = {
        1: "generating core.<NUM>",
        2: "total of <NUM> ddr error(s) detected and corrected",
        9: "zzzz qqqq wwww vvvv uuuu",
    }
    mapping, _ = backoff_map(templates, known=[1, 2], unknown=[9], min_similarity=0.9)
    assert mapping == {}


def test_backoff_is_deterministic_and_handles_missing_text():
    templates = {1: "generating core.<NUM>", 2: ""}
    first, _ = backoff_map(templates, known=[1], unknown=[2])
    second, _ = backoff_map(templates, known=[1], unknown=[2])
    assert first == second


def test_apply_backoff_replaces_only_mapped_ids():
    event_ids = np.array([[3, 99, 4], [99, 5, 3]], dtype=np.int16)
    out = apply_backoff(event_ids, {99: 4})
    assert np.array_equal(out, np.array([[3, 4, 4], [4, 5, 3]], dtype=np.int16))
    assert out.dtype == np.int16
