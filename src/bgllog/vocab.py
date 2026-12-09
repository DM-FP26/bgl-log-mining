"""Vocabulary: train-only template ids plus one UNK id (E2 row 7-8)."""

from __future__ import annotations

from collections import Counter

UNK_ID = 0


def build_vocab(train_counts: Counter[str], min_count: int = 5) -> dict[str, int]:
    """Masked template -> id. Deterministic: count desc, then template text."""
    kept = [(template, count) for template, count in train_counts.items() if count >= min_count]
    kept.sort(key=lambda item: (-item[1], item[0]))
    vocab = {"<UNK>": UNK_ID}
    for template, _count in kept:
        vocab[template] = len(vocab)
    return vocab


def encode(template: str, vocab: dict[str, int]) -> int:
    return vocab.get(template, UNK_ID)
