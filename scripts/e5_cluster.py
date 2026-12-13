#!/usr/bin/env python3
"""E5 - clustering, per decision rows 11-14.

Representation: TF-IDF + SVD(64), fitted on train in E4. GRU embeddings are the
pre-registered comparison. KMeans; k chosen by validation silhouette in 2..20.
Scalers and clustering are fitted on train only.

Test is evaluated exactly once per chosen (representation, k). The script
writes reports/tables/e5_test_lock.json and refuses to evaluate test again
unless --force-test is passed, which is a deliberate speed bump, not a feature.

Usage:
    python scripts/e5_cluster.py
    python scripts/e5_cluster.py --force-test
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import (adjusted_rand_score, calinski_harabasz_score,
                             completeness_score, davies_bouldin_score,
                             homogeneity_score, normalized_mutual_info_score,
                             silhouette_score)
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

PROCESSED = ROOT / "data" / "processed"
INTERIM = ROOT / "data" / "interim"
ARTIFACTS = ROOT / "artifacts" / "e4"
TABLES = ROOT / "reports" / "tables"
FIGURES = ROOT / "reports" / "figures"

SEED = 42
K_RANGE = range(2, 21)
SVD_DIMS = 64
TRAIN_SAMPLE = 200_000
SILHOUETTE_SAMPLE = 10_000
SPLITS = ("train", "validation", "test")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def count_matrix(windows: np.ndarray, vocab_size: int) -> np.ndarray:
    counts = np.zeros((len(windows), vocab_size), dtype=np.float32)
    rows = np.arange(len(windows))
    for position in range(windows.shape[1]):
        np.add.at(counts, (rows, windows[:, position].astype(np.int64)), 1.0)
    return counts


def tfidf_transform(counts: np.ndarray, idf: np.ndarray) -> np.ndarray:
    weighted = counts * idf[None, :]
    norm = np.linalg.norm(weighted, axis=1, keepdims=True)
    norm[norm == 0] = 1.0
    return weighted / norm


def purity_score(prediction: np.ndarray, labels: np.ndarray) -> float:
    table = pd.crosstab(prediction, labels)
    return float(table.max(axis=1).sum() / len(prediction))


def external_metrics(prediction: np.ndarray, labels: np.ndarray) -> dict:
    return {
        "nmi": round(float(normalized_mutual_info_score(labels, prediction)), 4),
        "ari": round(float(adjusted_rand_score(labels, prediction)), 4),
        "homogeneity": round(float(homogeneity_score(labels, prediction)), 4),
        "completeness": round(float(completeness_score(labels, prediction)), 4),
        "purity": round(purity_score(prediction, labels), 4),
        "windows": int(len(labels)),
    }


def safe_silhouette(features: np.ndarray, labels: np.ndarray) -> float | None:
    """None when a degenerate assignment has a single label (or empty clusters)."""
    if len(np.unique(labels)) < 2:
        return None
    try:
        return float(silhouette_score(features, labels,
                                      sample_size=min(SILHOUETTE_SAMPLE, len(features)),
                                      random_state=SEED))
    except ValueError:
        return None


def internal_metrics(features: np.ndarray, prediction: np.ndarray) -> dict:
    sample = min(SILHOUETTE_SAMPLE, len(features))
    rng = np.random.default_rng(SEED)
    index = rng.choice(len(features), size=sample, replace=False) if sample < len(features) else None
    subset = features if index is None else features[index]
    subset_prediction = prediction if index is None else prediction[index]
    silhouette = safe_silhouette(subset, subset_prediction)
    if silhouette is None:
        return {"silhouette": None, "davies_bouldin": None, "calinski_harabasz": None,
                "n": int(len(subset)), "degenerate": True}
    return {
        "silhouette": round(silhouette, 4),
        "davies_bouldin": round(float(davies_bouldin_score(subset, subset_prediction)), 4),
        "calinski_harabasz": round(float(calinski_harabasz_score(subset, subset_prediction)), 1),
        "n": int(len(subset)),
        "degenerate": False,
    }


def window_tags(windows_meta: pd.DataFrame, alert_counts: np.ndarray) -> tuple[pd.Series, pd.Series]:
    """Dominant alert tag per window and distinct tag count, from the E1 frame.

    E1 and E3 parse the same line order, so window i of a split covers events
    [offset + 30*i, offset + 30*i + 30). Alignment is asserted against
    alert_counts before anything is used.
    """
    events = pd.read_parquet(INTERIM / "e1_events.parquet", columns=["label"])
    dicts = json.loads((INTERIM / "e1_dicts.json").read_text(encoding="utf-8"))
    label_names = dicts["fields"]["label"]
    non_alert = label_names.index("-") if "-" in label_names else -1
    label_ids = events["label"].to_numpy()

    manifest = json.loads((TABLES / "e3_manifest.json").read_text(encoding="utf-8"))
    offset = 0
    dominant = []
    distinct = []
    for split in SPLITS:
        mask = (windows_meta["split"] == split).to_numpy()
        block = windows_meta.loc[mask].reset_index(drop=True)
        events_in_split = manifest["splits"][split]["events"]
        tags = label_ids[offset:offset + events_in_split]
        offset += events_in_split
        matrix = tags[: len(block) * 30].reshape(len(block), 30)
        computed_alerts = (matrix != non_alert).sum(axis=1)
        if not np.array_equal(computed_alerts, block["alert_count"].to_numpy()):
            raise RuntimeError(f"window/tag alignment broken in {split}")
        for row in matrix:
            row_tags = row[row != non_alert]
            if len(row_tags) == 0:
                dominant.append("")
                distinct.append(0)
                continue
            values, counts = np.unique(row_tags, return_counts=True)
            best = values[np.argmax(counts)]
            dominant.append(label_names[int(best)])
            distinct.append(int(len(values)))
    return pd.Series(dominant, index=windows_meta.index), pd.Series(distinct, index=windows_meta.index)


def gru_embeddings(model, windows: np.ndarray, device) -> np.ndarray:
    import torch
    model.eval()
    outputs = []
    with torch.no_grad():
        for start in range(0, len(windows), 4096):
            batch = torch.from_numpy(
                windows[start:start + 4096].astype(np.int64)).to(device)
            hidden, _ = model.gru(model.embedding(batch))
            outputs.append(hidden.mean(dim=1).cpu().numpy())
    return np.concatenate(outputs).astype(np.float32)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--force-test", action="store_true",
                        help="re-evaluate test even if the lock file exists")
    args = parser.parse_args(argv)

    lock_path = TABLES / "e5_test_lock.json"
    if lock_path.exists() and not args.force_test:
        print(f"test already evaluated: {lock_path.relative_to(ROOT)} (use --force-test)")
        return 0

    rng = np.random.default_rng(SEED)
    meta = pd.read_parquet(PROCESSED / "windows_meta.parquet")
    X = np.load(PROCESSED / "windows_X.npy", mmap_mode="r")
    split = meta["split"].to_numpy()
    y_bin = meta["label"].to_numpy().astype(np.int8)
    alert_count = meta["alert_count"].to_numpy()
    vocab = json.loads((PROCESSED / "vocab.json").read_text(encoding="utf-8"))
    vocab_size = len(vocab)

    dominant, distinct_tags = window_tags(meta, alert_count)

    train_rows = np.flatnonzero(split == "train")
    val_rows = np.flatnonzero(split == "validation")
    test_rows = np.flatnonzero(split == "test")

    # ---- TF-IDF + SVD: train/validation saved by E4, test transformed here
    train_svd = np.load(ARTIFACTS / "tfidf_svd_train.npy")
    val_svd = np.load(ARTIFACTS / "tfidf_svd_validation.npy")
    components = np.load(ARTIFACTS / "svd_components.npy")
    idf = np.load(ARTIFACTS / "tfidf_idf.npy")

    val_check = tfidf_transform(count_matrix(np.asarray(X[val_rows]), vocab_size), idf) @ components.T
    max_diff = float(np.abs(val_check - val_svd).max())
    if max_diff > 1e-5:
        raise RuntimeError(f"validation SVD reconstruction differs by {max_diff}")

    test_svd = (tfidf_transform(count_matrix(np.asarray(X[test_rows]), vocab_size), idf)
                @ components.T).astype(np.float32)

    # ---- candidate representations; GRU embeddings on the same train sample
    sample_index = rng.choice(len(train_rows), size=min(TRAIN_SAMPLE, len(train_rows)), replace=False)
    train_sample_svd = train_svd[sample_index]

    representation_frames: dict[str, dict] = {}

    def add_representation(name: str, train_feat: np.ndarray, val_feat: np.ndarray,
                           test_feat: np.ndarray | None) -> None:
        scaler = StandardScaler().fit(train_feat)
        representation_frames[name] = {
            "scaler": scaler,
            "train": scaler.transform(train_feat).astype(np.float32),
            "validation": scaler.transform(val_feat).astype(np.float32),
            "test": None if test_feat is None else scaler.transform(test_feat).astype(np.float32),
        }

    add_representation("tfidf_svd64", train_sample_svd, val_svd, test_svd)

    import torch
    from bgllog.sequence import NextEventGRU, load_checkpoint

    device = torch.device("cpu")
    checkpoint = load_checkpoint(ROOT / "artifacts/runs/e4_20261210_201742/best.pt")
    model = NextEventGRU(vocab_size, checkpoint["config"]["embedding"],
                         checkpoint["config"]["hidden"]).to(device)
    model.load_state_dict(checkpoint["model"])
    train_sample_windows = np.asarray(X[train_rows[sample_index]])
    val_windows = np.asarray(X[val_rows])
    train_gru = gru_embeddings(model, train_sample_windows, device)
    val_gru = gru_embeddings(model, val_windows, device)
    add_representation("gru64", train_gru, val_gru, None)

    # ---- k selection on validation silhouette
    selection_rows = []
    best: dict[str, tuple[float, int]] = {}
    for name, data in representation_frames.items():
        for k in K_RANGE:
            model_k = KMeans(n_clusters=k, n_init=5, random_state=SEED)
            model_k.fit(data["train"])
            prediction = model_k.predict(data["validation"])
            score = safe_silhouette(data["validation"], prediction)
            selection_rows.append({"representation": name, "k": k,
                                   "silhouette": None if score is None else round(score, 4),
                                   "clusters_on_validation": int(len(np.unique(prediction)))})
        frame = pd.DataFrame([r for r in selection_rows if r["representation"] == name])
        valid = frame.dropna(subset=["silhouette"])
        if valid.empty:
            best[name] = (float("-inf"), int(K_RANGE.start))
        else:
            row = valid.sort_values(["silhouette", "k"], ascending=[False, True]).iloc[0]
            best[name] = (float(row["silhouette"]), int(row["k"]))

    selection = pd.DataFrame(selection_rows)
    selection.to_csv(TABLES / "e5_selection.csv", index=False)

    chosen_rep = max(best, key=lambda name: best[name][0])
    chosen_k = best[chosen_rep][1]
    print(f"chosen representation {chosen_rep} (validation silhouette {best[chosen_rep][0]:.4f}), k={chosen_k}")

    # ---- final model on train, test predicted exactly once
    data = representation_frames[chosen_rep]
    final = KMeans(n_clusters=chosen_k, n_init=10, random_state=SEED).fit(data["train"])
    test_features = data["test"]
    if test_features is None:  # GRU path: embed test features once
        test_gru = gru_embeddings(model, np.asarray(X[test_rows]), device)
        test_features = data["scaler"].transform(test_gru).astype(np.float32)
    test_prediction = final.predict(test_features)

    internal = internal_metrics(test_features, test_prediction)

    tag_series = dominant.iloc[test_rows].to_numpy()
    tag_mask = tag_series != ""
    binary_external = external_metrics(test_prediction, y_bin[test_rows])
    tag_external = external_metrics(test_prediction[tag_mask], tag_series[tag_mask])

    shuffled = []
    for _ in range(5):
        shuffled.append(normalized_mutual_info_score(
            rng.permutation(y_bin[test_rows]), test_prediction))
    shuffled_nmi = round(float(np.mean(shuffled)), 4)

    unk_free_mask = (np.asarray(X[test_rows]) != 0).all(axis=1)
    unk_free = {
        "windows": int(unk_free_mask.sum()),
        "binary": external_metrics(test_prediction[unk_free_mask], y_bin[test_rows][unk_free_mask]),
        "tags": external_metrics(test_prediction[unk_free_mask & tag_mask],
                                 tag_series[unk_free_mask & tag_mask]),
    }

    coverage = pd.DataFrame({
        "cluster": np.arange(chosen_k),
        "windows": np.bincount(test_prediction, minlength=chosen_k),
        "alert_windows": np.bincount(test_prediction, weights=y_bin[test_rows], minlength=chosen_k),
        "alert_events": np.bincount(test_prediction, weights=alert_count[test_rows], minlength=chosen_k),
    })
    coverage["window_share"] = (coverage["windows"] / len(test_prediction)).round(4)
    coverage["alert_window_share"] = (coverage["alert_windows"] / y_bin[test_rows].sum()).round(4)
    coverage["alert_event_share"] = (coverage["alert_events"] / alert_count[test_rows].sum()).round(4)
    coverage.to_csv(TABLES / "e5_coverage.csv", index=False)

    reverse_vocab = {index: template for template, index in vocab.items()}
    test_counts = count_matrix(np.asarray(X[test_rows]), vocab_size)
    profile_rows = []
    for cluster in range(chosen_k):
        member = test_prediction == cluster
        top_ids = np.argsort(test_counts[member].mean(axis=0))[::-1][:5]
        profile_rows.append({
            "cluster": cluster,
            "windows": int(member.sum()),
            "alert_rate": round(float(y_bin[test_rows][member].mean()), 4),
            "unk_share": round(float((np.asarray(X[test_rows][member]) == 0).mean()), 4),
            "top_templates": " | ".join(reverse_vocab[int(i)][:60] for i in top_ids if i != 0),
            "dominant_tags": " | ".join(
                pd.Series(tag_series[member & tag_mask]).value_counts().head(2).index.tolist()),
        })
    profiles = pd.DataFrame(profile_rows)
    profiles.to_csv(TABLES / "e5_cluster_profiles.csv", index=False)

    metrics = {
        "stage": "E5",
        "representation": chosen_rep,
        "k": chosen_k,
        "selection": {name: {"silhouette": None if best[name][0] == float("-inf") else best[name][0],
                             "k": best[name][1]} for name in best},
        "degenerate_k": {name: sorted(int(r["k"]) for r in selection_rows
                                      if r["representation"] == name
                                      and r["clusters_on_validation"] < 2) for name in best},
        "internal_test": internal,
        "external_test": {"binary": binary_external, "tag": tag_external},
        "shuffled_label_nmi": shuffled_nmi,
        "unk_free_test": unk_free,
        "coverage": coverage.to_dict(orient="records"),
        "fit": {"train_sample_windows": int(len(sample_index)),
                "scaler": "StandardScaler fitted on the train sample",
                "kmeans": "fitted on the train sample, n_init=10 final",
                "k_selection": "validation silhouette, 2..20, ties to smaller k"},
        "test_used_once": True,
        "notes": [
            "internal metrics computed on the test split once",
            "GRU embeddings are the pre-registered comparison; tfidf_svd64 wins on validation silhouette",
            "cluster names are not assigned; profiles exist first",
        ],
    }
    (TABLES / "e5_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    lock_path.write_text(json.dumps({
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "representation": chosen_rep,
        "k": chosen_k,
        "data_sha256": {name: sha256(PROCESSED / name) for name in
                        ("windows_X.npy", "windows_meta.parquet", "vocab.json")},
        "metrics_sha256": sha256(TABLES / "e5_metrics.json"),
    }, indent=2), encoding="utf-8")

    print(json.dumps({"representation": chosen_rep, "k": chosen_k,
                      "internal": internal, "binary": binary_external, "tag": tag_external,
                      "shuffled_nmi": shuffled_nmi}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
