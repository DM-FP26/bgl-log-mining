"""E4 baselines: next-event prediction (E2 row 10).

All accuracy numbers are next-event top-1 over positions inside a window.
Targets and predictions use template ids; id 0 is UNK.
"""

from __future__ import annotations

import numpy as np

UNK_ID = 0


def position_masks(inputs: np.ndarray, targets: np.ndarray) -> dict[str, np.ndarray]:
    """Subsets the spec asks to report separately."""
    return {
        "all": np.ones(targets.shape, dtype=bool),
        "unk_free": targets != UNK_ID,
        "change": targets != inputs,
    }


def majority_next(targets: np.ndarray, vocab_size: int) -> int:
    counts = np.bincount(targets.ravel().astype(np.int64), minlength=vocab_size)
    return int(counts.argmax())


def repeat_last(inputs: np.ndarray) -> np.ndarray:
    return inputs


def bigram_table(inputs: np.ndarray, targets: np.ndarray, vocab_size: int) -> np.ndarray:
    """table[current, next] = count, flattened to one array."""
    flat = inputs.ravel().astype(np.int64) * vocab_size + targets.ravel().astype(np.int64)
    counts = np.bincount(flat, minlength=vocab_size * vocab_size)
    return counts.reshape(vocab_size, vocab_size)


def bigram_predict(inputs: np.ndarray, table: np.ndarray, fallback: int) -> np.ndarray:
    best = table.argmax(axis=1)
    seen = table.sum(axis=1) > 0
    prediction = np.take(best, inputs.astype(np.int64))
    return np.where(seen[inputs.astype(np.int64)], prediction, fallback)


def accuracy(prediction: np.ndarray, targets: np.ndarray, mask: np.ndarray) -> float:
    if not mask.any():
        return float("nan")
    return float((prediction[mask] == targets[mask]).mean())
