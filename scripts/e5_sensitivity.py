#!/usr/bin/env python3
"""E5 sensitivity: validation-only comparison of the two representations.

The lock chose the representation by validation silhouette. Silhouette is not
directly comparable across feature spaces, so this script reports external
validation NMI for both candidates at their selected k. Validation only; test
is not read.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import normalized_mutual_info_score
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from e5_cluster import (ARTIFACTS, PROCESSED, SEED, SPLITS, TABLES,  # noqa: E402
                        gru_embeddings, safe_silhouette, window_tags)
from bgllog.sequence import NextEventGRU, load_checkpoint  # noqa: E402

TRAIN_SAMPLE = 200_000


def main() -> int:
    import torch

    meta = pd.read_parquet(PROCESSED / "windows_meta.parquet")
    X = np.load(PROCESSED / "windows_X.npy", mmap_mode="r")
    split = meta["split"].to_numpy()
    y_bin = meta["label"].to_numpy().astype(np.int8)
    dominant, _ = window_tags(meta, meta["alert_count"].to_numpy())

    rng = np.random.default_rng(SEED)
    train_rows = np.flatnonzero(split == "train")
    val_rows = np.flatnonzero(split == "validation")
    sample = rng.choice(len(train_rows), size=min(TRAIN_SAMPLE, len(train_rows)), replace=False)

    metrics = json.loads((TABLES / "e5_metrics.json").read_text(encoding="utf-8"))
    k_svd = metrics["selection"]["tfidf_svd64"]["k"]
    k_gru = metrics["selection"]["gru64"]["k"]

    train_svd = np.load(ARTIFACTS / "tfidf_svd_train.npy")[sample]
    val_svd = np.load(ARTIFACTS / "tfidf_svd_validation.npy")

    vocab = json.loads((PROCESSED / "vocab.json").read_text(encoding="utf-8"))
    checkpoint = load_checkpoint(ROOT / "artifacts/runs/e4_20261210_201742/best.pt")
    model = NextEventGRU(len(vocab), checkpoint["config"]["embedding"],
                         checkpoint["config"]["hidden"])
    model.load_state_dict(checkpoint["model"])
    device = torch.device("cpu")
    train_gru = gru_embeddings(model, np.asarray(X[train_rows[sample]]), device)
    val_gru = gru_embeddings(model, np.asarray(X[val_rows]), device)

    tag = dominant.iloc[val_rows].to_numpy()
    tag_mask = tag != ""
    rows = []
    for name, train_feat, val_feat, k in (
            ("tfidf_svd64", train_svd, val_svd, k_svd),
            ("gru64", train_gru, val_gru, k_gru)):
        scaler = StandardScaler().fit(train_feat)
        clusterer = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(scaler.transform(train_feat))
        prediction = clusterer.predict(scaler.transform(val_feat))
        rows.append({
            "representation": name,
            "k": k,
            "validation_silhouette": round(safe_silhouette(scaler.transform(val_feat), prediction), 4),
            "binary_nmi": round(float(normalized_mutual_info_score(y_bin[val_rows], prediction)), 4),
            "tag_nmi": round(float(normalized_mutual_info_score(tag[tag_mask], prediction[tag_mask])), 4),
            "tag_windows": int(tag_mask.sum()),
            "populated_clusters": int(len(np.unique(prediction))),
        })
    table = pd.DataFrame(rows)
    table.to_csv(TABLES / "e5_validation_sensitivity.csv", index=False)
    print(table.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
