#!/usr/bin/env python3
"""E4 - baselines and count representations (no test data used).

Baselines are exact and cheap: majority, repeat-last, bigram. They are the
bar the GRU has to clear. TF-IDF + SVD is fitted on train and saved for E5.

Usage:
    python scripts/e4_baselines.py [--force]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfTransformer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bgllog.baselines import (accuracy, bigram_predict, bigram_table,  # noqa: E402
                              majority_next, position_masks, repeat_last)

PROCESSED = ROOT / "data" / "processed"
TABLES = ROOT / "reports" / "tables"
ARTIFACTS = ROOT / "artifacts" / "e4"
SVD_DIMS = 64
SEED = 42


def load() -> tuple[np.ndarray, pd.DataFrame, int]:
    X = np.load(PROCESSED / "windows_X.npy")
    meta = pd.read_parquet(PROCESSED / "windows_meta.parquet")
    vocab = json.loads((PROCESSED / "vocab.json").read_text(encoding="utf-8"))
    return X, meta, len(vocab)


def counts_matrix(windows: np.ndarray, vocab_size: int) -> csr_matrix:
    n, length = windows.shape
    rows = np.repeat(np.arange(n, dtype=np.int32), length)
    cols = windows.ravel().astype(np.int32)
    data = np.ones(len(rows), dtype=np.float32)
    matrix = csr_matrix((data, (rows, cols)), shape=(n, vocab_size))
    matrix.sum_duplicates()
    return matrix


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    TABLES.mkdir(parents=True, exist_ok=True)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    X, meta, vocab_size = load()
    split = meta["split"].to_numpy()
    inputs, targets = X[:, :-1], X[:, 1:]

    train = split == "train"
    val = split == "validation"
    train_inputs, train_targets = inputs[train], targets[train]
    val_inputs, val_targets = inputs[val], targets[val]

    fallback = majority_next(train_targets, vocab_size)
    table = bigram_table(train_inputs, train_targets, vocab_size)
    predictors = {
        "majority_next": lambda current: np.full_like(current, fallback),
        "repeat_last": repeat_last,
        "bigram": lambda current: bigram_predict(current, table, fallback),
    }

    rows = []
    for split_name, current, target in (
        ("train", train_inputs, train_targets),
        ("validation", val_inputs, val_targets),
    ):
        masks = position_masks(current, target)
        for model, predict in predictors.items():
            prediction = predict(current)
            for subset, mask in masks.items():
                rows.append({
                    "model": model,
                    "split": split_name,
                    "subset": subset,
                    "accuracy": round(accuracy(prediction, target, mask), 4),
                    "positions": int(mask.sum()),
                })
    baselines = pd.DataFrame(rows)
    baselines.to_csv(TABLES / "e4_baselines.csv", index=False)

    # Count representations for E5: TF-IDF fitted on train, SVD(64) on train.
    train_matrix = counts_matrix(X[train], vocab_size)
    val_matrix = counts_matrix(X[val], vocab_size)
    tfidf = TfidfTransformer()
    train_tfidf = tfidf.fit_transform(train_matrix)
    val_tfidf = tfidf.transform(val_matrix)
    svd = TruncatedSVD(n_components=SVD_DIMS, random_state=SEED)
    train_svd = svd.fit_transform(train_tfidf).astype(np.float32)
    val_svd = svd.transform(val_tfidf).astype(np.float32)
    np.save(ARTIFACTS / "tfidf_svd_train.npy", train_svd)
    np.save(ARTIFACTS / "tfidf_svd_validation.npy", val_svd)
    np.save(ARTIFACTS / "svd_components.npy", svd.components_)
    np.save(ARTIFACTS / "tfidf_idf.npy", tfidf.idf_)

    summary = {
        "vocab_size": vocab_size,
        "positions": {"train": int(train_targets.size), "validation": int(val_targets.size)},
        "majority_template_id": fallback,
        "bigram_seen_pairs": int((table.sum(axis=1) > 0).sum()),
        "representation": {
            "tfidf": "fit on train windows only",
            "svd_dims": SVD_DIMS,
            "explained_variance": round(float(svd.explained_variance_ratio_.sum()), 4),
            "train_shape": list(train_svd.shape),
            "validation_shape": list(val_svd.shape),
        },
        "test_used": False,
    }
    (TABLES / "e4_representations.json").write_text(json.dumps(summary, indent=2),
                                                    encoding="utf-8")

    print(baselines.to_string(index=False))
    print()
    print(f"SVD explained variance "
          f"{summary['representation']['explained_variance']:.3f}, "
          f"shapes {train_svd.shape} / {val_svd.shape}")
    print("test split never read by this script")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
