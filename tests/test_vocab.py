from collections import Counter

from bgllog.vocab import UNK_ID, build_vocab, encode


def test_vocab_keeps_only_frequent_train_templates():
    counts = Counter({"common": 10, "borderline": 5, "rare": 4, "one": 1})
    vocab = build_vocab(counts, min_count=5)
    assert "common" in vocab and "borderline" in vocab
    assert "rare" not in vocab and "one" not in vocab
    assert vocab["<UNK>"] == UNK_ID


def test_unseen_template_maps_to_unk():
    vocab = build_vocab(Counter({"seen": 10}))
    assert encode("seen", vocab) != UNK_ID
    assert encode("never seen in train", vocab) == UNK_ID


def test_vocab_is_deterministic():
    counts = Counter({"b": 5, "a": 5, "c": 9})
    assert build_vocab(counts) == build_vocab(counts)
    vocab = build_vocab(counts)
    assert vocab["c"] < vocab["a"] < vocab["b"]
