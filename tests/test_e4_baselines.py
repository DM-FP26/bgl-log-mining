import numpy as np

from bgllog.baselines import (accuracy, bigram_predict, bigram_table,
                              majority_next, position_masks, repeat_last)

V = 6


def toy():
    # two sequences: 1,2,3,4 and 1,2,3,5
    inputs = np.array([[1, 2, 3]], dtype=np.int32)
    targets = np.array([[2, 3, 4]], dtype=np.int32)
    return inputs, targets


def test_majority_picks_most_frequent_target():
    _, targets = toy()
    assert majority_next(targets, V) == 2


def test_repeat_last_copies_current_event():
    inputs, _ = toy()
    assert (repeat_last(inputs) == inputs).all()


def test_bigram_learns_the_observed_transition():
    inputs, targets = toy()
    table = bigram_table(inputs, targets, V)
    prediction = bigram_predict(inputs, table, fallback=0)
    assert prediction.tolist() == [[2, 3, 4]]


def test_bigram_falls_back_for_unseen_current_event():
    inputs, targets = toy()
    table = bigram_table(inputs, targets, V)
    unseen = np.array([[5]], dtype=np.int32)
    assert bigram_predict(unseen, table, fallback=1).tolist() == [[1]]


def test_position_masks_split_unk_and_change_positions():
    inputs = np.array([[1, 2, 0]], dtype=np.int32)
    targets = np.array([[2, 2, 3]], dtype=np.int32)
    masks = position_masks(inputs, targets)
    assert masks["all"].tolist() == [[True, True, True]]
    assert masks["unk_free"].tolist() == [[True, True, True]]
    assert masks["change"].tolist() == [[True, False, True]]


def test_accuracy_respects_mask():
    prediction = np.array([[1, 1, 1]])
    targets = np.array([[1, 2, 2]])
    mask = np.array([[True, False, True]])
    assert accuracy(prediction, targets, mask) == 0.5
