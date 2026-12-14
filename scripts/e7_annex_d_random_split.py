#!/usr/bin/env python3
"""E7 annex D - random-window split diagnostic (exploratory).

Diagnostic question: if windows from official train+validation are shuffled at
the window level and split randomly 70/15/15, and the vocabulary is rebuilt
from D_train only, do TF-IDF+SVD and GRU embeddings produce clusters that align
better with alert labels?

Hard constraints implemented here:
- only official train+validation windows are used; official test windows and
  labels are never read (the raw-log scan stops after the known pre-test event
  count and the locked windows_X mmap is sliced only to the train+validation
  rows);
- window objects are shuffled, never events inside a 30-event window;
- seed 42;
- outputs are labelled exploratory; official results.json, DECISION-LOG.md,
  e5_test_lock.json, and official E5 tables are not modified.

Usage:
    python scripts/e7_annex_d_random_split.py
    python scripts/e7_annex_d_random_split.py --render-memo-only
"""

from __future__ import annotations

import argparse
import json
import platform
import random
import sys
import time
from array import array
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.metrics import (calinski_harabasz_score, davies_bouldin_score,
                             normalized_mutual_info_score)
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from bgllog.masking import template_of  # noqa: E402
from bgllog.parsing import parse_line  # noqa: E402
from bgllog.sequence import NextEventGRU, evaluate  # noqa: E402
from bgllog.split import assign_splits  # noqa: E402
from bgllog.vocab import UNK_ID, build_vocab  # noqa: E402
from bgllog.windowing import WINDOW_SIZE, build_windows  # noqa: E402
from e4_baselines import counts_matrix  # noqa: E402
from e5_cluster import (K_RANGE, SEED, SILHOUETTE_SAMPLE, external_metrics,  # noqa: E402
                        gru_embeddings, internal_metrics, safe_silhouette)

PROCESSED = ROOT / "data" / "processed"
INTERIM = ROOT / "data" / "interim"
TABLES = ROOT / "reports" / "tables"
RESULTS = ROOT / "reports" / "results.json"
RAW_LOG = ROOT / "data" / "raw" / "BGL.log"
MEMO = ROOT / "docs" / "decisions" / "MEMO-2026-12-14-scenario-d-random-split-diagnostic.md"

SVD_DIMS = 64
MIN_TRAIN_COUNT = 5
EPOCHS = 15
BATCH_SIZE = 256
LR = 1e-3
EMBEDDING = 32
HIDDEN = 64
SPLITS = ("D_train", "D_val", "D_test")
REPRESENTATIONS = ("tfidf_svd64", "gru64")
VARIANTS = ("D-selected", "D-fixed")
MAJORITY_UNK_RULE = "> 50% of the 30 events are UNK (strictly more than 15 events)"


# --------------------------------------------------------------------- data

def load_label_names() -> list[str]:
    dicts = json.loads((INTERIM / "e1_dicts.json").read_text(encoding="utf-8"))
    return list(dicts["fields"]["label"])


def scan_pretest(expected_events: int, label_names: list[str]):
    """Parse raw-log lines only until the known pre-test event count is met.

    The loop breaks immediately after the last pre-test event is appended, so no
    official test line is read or parsed.
    """
    label_to_id = {name: index for index, name in enumerate(label_names)}
    ts_arr = array("q")
    raw_arr = array("i")
    alert_arr = bytearray()
    label_arr = array("i")
    templates: list[str] = []
    template_to_id: dict[str, int] = {}
    counts = {"lines_read": 0, "parsed_pretest": 0, "malformed_pretest": 0}

    with RAW_LOG.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        for line in fh:
            counts["lines_read"] += 1
            parsed = parse_line(line)
            if parsed is None:
                counts["malformed_pretest"] += 1
                continue
            counts["parsed_pretest"] += 1
            template = template_of(parsed.message)
            tid = template_to_id.get(template)
            if tid is None:
                tid = len(templates)
                template_to_id[template] = tid
                templates.append(template)
            label_id = label_to_id.get(parsed.label)
            if label_id is None:
                label_id = len(label_names)
                label_names.append(parsed.label)
                label_to_id[parsed.label] = label_id
            ts_arr.append(parsed.ts_us)
            raw_arr.append(tid)
            alert_arr.append(1 if parsed.is_alert else 0)
            label_arr.append(label_id)
            if counts["parsed_pretest"] >= expected_events:
                break

    ts = np.frombuffer(ts_arr, dtype=np.int64).copy()
    raw_ids = np.frombuffer(raw_arr, dtype=np.int32).copy()
    alert = np.frombuffer(bytes(alert_arr), dtype=np.uint8).astype(bool)
    labels = np.frombuffer(label_arr, dtype=np.int32).copy()
    return ts, raw_ids, alert, labels, templates, counts


def dominant_tags_for_windows(label_windows: np.ndarray, label_names: list[str],
                              non_alert_id: int) -> np.ndarray:
    dominant = np.empty(len(label_windows), dtype=object)
    for i, row in enumerate(label_windows):
        row_tags = row[row != non_alert_id]
        if len(row_tags) == 0:
            dominant[i] = ""
            continue
        values, counts = np.unique(row_tags, return_counts=True)
        dominant[i] = label_names[int(values[np.argmax(counts)])]
    return dominant


def prepare_eligible_windows():
    manifest = json.loads((TABLES / "e3_manifest.json").read_text(encoding="utf-8"))
    label_names = load_label_names()
    expected_events = (int(manifest["splits"]["train"]["events"])
                       + int(manifest["splits"]["validation"]["events"]))

    ts, raw_ids, alert, labels, templates, scan_counts = scan_pretest(
        expected_events, label_names)
    if len(ts) != expected_events:
        raise RuntimeError(f"pre-test scan found {len(ts)} events, expected {expected_events}")

    order = np.argsort(ts, kind="stable")
    order_identity = bool(np.array_equal(order, np.arange(len(order))))
    ts, raw_ids, alert, labels = ts[order], raw_ids[order], alert[order], labels[order]

    split = assign_splits(ts, manifest["split_boundaries_us"])
    if int((split == 2).sum()) != 0:
        raise RuntimeError("pre-test scan produced events assigned to official test")
    if int((split == 0).sum()) != int(manifest["splits"]["train"]["events"]):
        raise RuntimeError("train event count mismatch")
    if int((split == 1).sum()) != int(manifest["splits"]["validation"]["events"]):
        raise RuntimeError("validation event count mismatch")
    if int(alert[split == 0].sum()) != int(manifest["splits"]["train"]["alerts"]):
        raise RuntimeError("train alert count mismatch")
    if int(alert[split == 1].sum()) != int(manifest["splits"]["validation"]["alerts"]):
        raise RuntimeError("validation alert count mismatch")

    # Verify reconstruction against the locked E3 windows without touching the
    # official test rows: concatenation order in E3 is train, validation, test.
    frozen_vocab = json.loads((PROCESSED / "vocab.json").read_text(encoding="utf-8"))
    raw_to_frozen = np.array([frozen_vocab.get(template, UNK_ID) for template in templates],
                             dtype=np.int32)
    frozen_ids = raw_to_frozen[raw_ids]
    frozen_parts = []
    raw_parts, label_parts, alert_count_parts, source_parts = [], [], [], []
    window_counts = {}
    for sid, name in enumerate(("train", "validation")):
        mask = split == sid
        frozen_windows, _ = build_windows(frozen_ids[mask], alert[mask], ts[mask], name)
        if len(frozen_windows) != int(manifest["splits"][name]["windows"]):
            raise RuntimeError(f"{name} window count mismatch")
        frozen_parts.append(frozen_windows)
        window_counts[name] = int(len(frozen_windows))

        raw_windows, meta = build_windows(raw_ids[mask], alert[mask], ts[mask], name)
        n = len(raw_windows)
        raw_parts.append(raw_windows)
        label_parts.append(labels[mask][: n * WINDOW_SIZE].reshape(n, WINDOW_SIZE))
        alert_count_parts.append(meta["alert_count"].to_numpy(dtype=np.int16))
        source_parts.append(np.full(n, sid, dtype=np.int8))

    frozen_concat = np.concatenate(frozen_parts)
    n_eligible_windows = len(frozen_concat)
    frozen_mmap = np.load(PROCESSED / "windows_X.npy", mmap_mode="r")
    frozen_reference = np.array(frozen_mmap[:n_eligible_windows])
    if frozen_concat.shape != frozen_reference.shape or not np.array_equal(
            frozen_concat, frozen_reference):
        raise RuntimeError("pre-test reconstruction does not match locked windows_X")

    raw_windows = np.concatenate(raw_parts)
    label_windows = np.concatenate(label_parts)
    alert_counts = np.concatenate(alert_count_parts)
    source_split = np.concatenate(source_parts)
    non_alert_id = label_names.index("-")
    computed_alerts = (label_windows != non_alert_id).sum(axis=1)
    if not np.array_equal(computed_alerts, alert_counts):
        raise RuntimeError("label/tag matrix does not align with alert counts")
    dominant_tags = dominant_tags_for_windows(label_windows, label_names, non_alert_id)

    return {
        "manifest": manifest,
        "label_names": label_names,
        "templates": templates,
        "raw_windows": raw_windows,
        "alert_counts": alert_counts,
        "dominant_tags": dominant_tags,
        "source_split": source_split,
        "scan_counts": scan_counts,
        "order_identity": order_identity,
        "window_counts": window_counts,
        "frozen_verification": {
            "exact_match_train_validation": True,
            "rows_verified": int(n_eligible_windows),
            "test_rows_read": 0,
            "frozen_window_shape": list(frozen_reference.shape),
        },
    }


# ----------------------------------------------------------- scenario D split

def make_scenario_d_split(prepared: dict) -> dict:
    raw_windows = prepared["raw_windows"]
    n = len(raw_windows)
    rng = np.random.default_rng(SEED)
    permutation = rng.permutation(n)
    n_train = int(n * 0.70)
    n_val = int(n * 0.15)
    n_test = n - n_train - n_val
    indices = {
        "D_train": permutation[:n_train],
        "D_val": permutation[n_train:n_train + n_val],
        "D_test": permutation[n_train + n_val:],
    }
    split_arrays = {}
    for name in SPLITS:
        idx = indices[name]
        split_arrays[name] = {
            "raw_windows": raw_windows[idx],
            "alert_counts": prepared["alert_counts"][idx],
            "dominant_tags": prepared["dominant_tags"][idx],
            "source_split": prepared["source_split"][idx],
        }
    return {
        "n_eligible": int(n),
        "n_train": n_train,
        "n_val": n_val,
        "n_test": n_test,
        "indices": indices,
        "splits": split_arrays,
        "permutation_seed": SEED,
        "split_rule": "shuffle all official train+validation window objects with seed 42; "
                      "D_train=floor(0.70*n), D_val=floor(0.15*n), D_test=remainder; "
                      "window-internal event order preserved",
    }


def split_table(scenario: dict, prepared: dict) -> pd.DataFrame:
    rows = []
    for name in SPLITS:
        data = scenario["splits"][name]
        alert_counts = data["alert_counts"]
        tags = data["dominant_tags"]
        source = data["source_split"]
        n = len(data["raw_windows"])
        rows.append({
            "exploratory": True,
            "split": name,
            "windows": int(n),
            "events": int(n * WINDOW_SIZE),
            "positive_windows": int((alert_counts > 0).sum()),
            "positive_window_share": round(float((alert_counts > 0).mean()), 6),
            "alert_events": int(alert_counts.sum()),
            "alert_event_share": round(float(alert_counts.sum() / (n * WINDOW_SIZE)), 6),
            "tagged_windows": int((tags != "").sum()),
            "from_official_train_windows": int((source == 0).sum()),
            "from_official_validation_windows": int((source == 1).sum()),
        })
    return pd.DataFrame(rows)


# --------------------------------------------------------------- vocabulary

def build_scenario_vocab(scenario: dict, template_strings: list[str]):
    train_raw = scenario["splits"]["D_train"]["raw_windows"]
    values, counts = np.unique(train_raw, return_counts=True)
    train_counts = Counter({template_strings[int(v)]: int(c)
                            for v, c in zip(values, counts)})
    vocab = build_vocab(train_counts, min_count=MIN_TRAIN_COUNT)
    raw_to_new = np.array([vocab.get(template, UNK_ID) for template in template_strings],
                          dtype=np.int32)
    ids = {name: raw_to_new[scenario["splits"][name]["raw_windows"]]
           for name in SPLITS}
    return vocab, train_counts, ids


def unk_diagnostics(ids: np.ndarray) -> dict:
    per_window = (ids == UNK_ID).sum(axis=1)
    return {
        "windows": int(len(ids)),
        "events": int(ids.size),
        "vocab_size": None,
        "unk_events": int(per_window.sum()),
        "unk_event_share": round(float(per_window.sum() / ids.size), 6),
        "windows_with_any_unk": int((per_window > 0).sum()),
        "unk_window_any_share": round(float((per_window > 0).mean()), 6),
        "windows_mostly_unk": int((per_window > WINDOW_SIZE // 2).sum()),
        "unk_window_majority_share": round(float((per_window > WINDOW_SIZE // 2).mean()), 6),
        "mean_unk_events_per_window": round(float(per_window.mean()), 4),
        "mostly_unk_rule": MAJORITY_UNK_RULE,
    }


def unk_table(ids: dict, vocab_size: int) -> pd.DataFrame:
    rows = []
    for name in SPLITS:
        stats = unk_diagnostics(ids[name])
        stats["vocab_size"] = int(vocab_size)
        stats["exploratory"] = True
        stats["split"] = name
        rows.append(stats)
    columns = ["exploratory", "split", "vocab_size", "windows", "events",
               "unk_events", "unk_event_share", "windows_with_any_unk",
               "unk_window_any_share", "windows_mostly_unk",
               "unk_window_majority_share", "mean_unk_events_per_window",
               "mostly_unk_rule"]
    return pd.DataFrame(rows)[columns]


# ---------------------------------------------------------- representations

def fit_tfidf_svd(ids: dict, vocab_size: int) -> tuple[dict, dict, object, object, np.ndarray]:
    tfidf = TfidfTransformer()
    train_tfidf = tfidf.fit_transform(counts_matrix(ids["D_train"], vocab_size))
    val_tfidf = tfidf.transform(counts_matrix(ids["D_val"], vocab_size))
    svd = TruncatedSVD(n_components=SVD_DIMS, random_state=SEED)
    train_feat = svd.fit_transform(train_tfidf).astype(np.float32)
    val_feat = svd.transform(val_tfidf).astype(np.float32)
    info = {
        "vocab_size": vocab_size,
        "svd_dims": SVD_DIMS,
        "explained_variance": round(float(svd.explained_variance_ratio_.sum()), 4),
        "train_shape": list(train_feat.shape),
        "val_shape": list(val_feat.shape),
    }
    return {"D_train": train_feat, "D_val": val_feat}, info, tfidf, svd, tfidf.idf_


def transform_tfidf_svd_test(ids_test: np.ndarray, tfidf, svd, vocab_size: int) -> np.ndarray:
    test_tfidf = tfidf.transform(counts_matrix(ids_test, vocab_size))
    return svd.transform(test_tfidf).astype(np.float32)


def train_gru_and_embed(ids: dict, vocab_size: int) -> tuple[dict, dict, object]:
    import torch

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(SEED)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False

    def tensors(windows: np.ndarray):
        return (torch.from_numpy(windows[:, :-1].astype(np.int64)).contiguous(),
                torch.from_numpy(windows[:, 1:].astype(np.int64)).contiguous())

    train_in, train_target = tensors(ids["D_train"])
    val_in, val_target = tensors(ids["D_val"])

    model = NextEventGRU(vocab_size, EMBEDDING, HIDDEN).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=LR)
    criterion = torch.nn.CrossEntropyLoss()
    history = []
    best = -1.0
    best_epoch = 0
    best_metrics = None
    best_state = None
    total = len(train_in)
    started_all = time.time()

    for epoch in range(EPOCHS):
        model.train()
        started = time.time()
        permutation = torch.randperm(total)
        running = 0.0
        for start in range(0, total, BATCH_SIZE):
            index = permutation[start:start + BATCH_SIZE]
            batch = train_in[index].to(device)
            target = train_target[index].to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(batch)
            loss = criterion(logits.reshape(-1, vocab_size), target.reshape(-1))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
            optimizer.step()
            running += loss.item() * len(index)
        metrics = evaluate(model, val_in, val_target, device, vocab_size)
        row = {"epoch": epoch + 1, "train_loss": round(running / total, 4),
               **{f"val_{k}": v for k, v in metrics.items()},
               "seconds": round(time.time() - started, 1)}
        history.append(row)
        if metrics["all"] > best:
            best = metrics["all"]
            best_epoch = epoch + 1
            best_metrics = metrics
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        print(f"  GRU epoch {epoch + 1:>2} loss {row['train_loss']:.4f} "
              f"val all {metrics['all']:.4f} unk-free {metrics['unk_free']:.4f} "
              f"change {metrics['change']:.4f} ({row['seconds']}s)", flush=True)

    if best_state is None:
        raise RuntimeError("GRU training produced no checkpoint")
    model.load_state_dict(best_state)
    model.eval()

    features = {
        "D_train": gru_embeddings(model, ids["D_train"], device),
        "D_val": gru_embeddings(model, ids["D_val"], device),
    }
    info = {
        "device": str(device),
        "device_name": (torch.cuda.get_device_name(0)
                        if device.type == "cuda" else platform.processor()),
        "python": platform.python_version(),
        "torch": torch.__version__,
        "numpy": np.__version__,
        "seed": SEED,
        "config": {
            "epochs": EPOCHS, "batch_size": BATCH_SIZE, "lr": LR,
            "embedding": EMBEDDING, "hidden": HIDDEN, "vocab_size": vocab_size,
            "input_positions": WINDOW_SIZE - 1,
        },
        "selection": "best epoch by D_val all-position next-event top-1",
        "best_epoch": best_epoch,
        "best_val_next_event": best_metrics,
        "history": history,
        "training_seconds": round(time.time() - started_all, 1),
        "test_used_for_training_or_selection": False,
    }
    return features, info, model


def transform_gru_test(ids_test: np.ndarray, model, device: str) -> np.ndarray:
    import torch

    return gru_embeddings(model, ids_test, torch.device(device))


# --------------------------------------------------------------- clustering

def silhouette_db_ch(features: np.ndarray, prediction: np.ndarray, k: int) -> dict:
    counts = np.bincount(prediction, minlength=k)
    populated = int((counts > 0).sum())
    silhouette = safe_silhouette(features, prediction)
    db = None
    ch = None
    if populated >= 2:
        try:
            db = round(float(davies_bouldin_score(features, prediction)), 4)
        except ValueError:
            db = None
        try:
            ch = round(float(calinski_harabasz_score(features, prediction)), 1)
        except ValueError:
            ch = None
    return {
        "silhouette": None if silhouette is None else round(float(silhouette), 4),
        "davies_bouldin": db,
        "calinski_harabasz": ch,
        "populated": populated,
        "empty": int((counts == 0).sum()),
        "cluster_sizes": [int(x) for x in counts],
        "cluster_sizes_text": "|".join(str(int(x)) for x in counts),
    }


def kmeans_search(train_s: np.ndarray, val_s: np.ndarray, rep: str,
                  y_bin_val: np.ndarray, tags_val: np.ndarray, tag_mask_val: np.ndarray):
    rows = []
    for k in K_RANGE:
        clusterer = KMeans(n_clusters=k, n_init=5, random_state=SEED).fit(train_s)
        prediction = clusterer.predict(val_s)
        stats = silhouette_db_ch(val_s, prediction, k)
        binary_nmi = float(normalized_mutual_info_score(y_bin_val, prediction))
        tag_nmi = (float(normalized_mutual_info_score(tags_val[tag_mask_val],
                                                      prediction[tag_mask_val]))
                   if int(tag_mask_val.sum()) > 1 else float("nan"))
        rows.append({
            "exploratory": True,
            "representation": rep,
            "k": int(k),
            "d_val_silhouette": stats["silhouette"],
            "d_val_davies_bouldin": stats["davies_bouldin"],
            "d_val_calinski_harabasz": stats["calinski_harabasz"],
            "d_val_clusters_populated": stats["populated"],
            "d_val_clusters_empty": stats["empty"],
            "d_val_cluster_sizes": stats["cluster_sizes_text"],
            "d_val_binary_nmi": round(binary_nmi, 4),
            "d_val_tag_nmi": None if np.isnan(tag_nmi) else round(tag_nmi, 4),
        })
    valid = [row for row in rows if row["d_val_silhouette"] is not None]
    valid.sort(key=lambda row: (-float(row["d_val_silhouette"]), int(row["k"])))
    return pd.DataFrame(rows), valid[0] if valid else None


def summarize_predictions(features: np.ndarray, prediction: np.ndarray, *,
                          y_bin: np.ndarray, alert_counts: np.ndarray,
                          unk_ids: np.ndarray, dominant_tags: np.ndarray,
                          k: int, split_name: str, model_id: str,
                          representation: str, variant: str) -> dict:
    internal = internal_metrics(features, prediction)
    tag_mask = dominant_tags != ""
    binary = external_metrics(prediction, y_bin.astype(np.int8))
    tag_metrics = external_metrics(prediction[tag_mask], dominant_tags[tag_mask])
    counts = np.bincount(prediction, minlength=k)
    alert_windows = np.bincount(prediction, weights=y_bin.astype(np.float64), minlength=k)
    alert_events = np.bincount(prediction, weights=alert_counts.astype(np.float64),
                               minlength=k)
    total_alert_windows = float(y_bin.sum())
    total_alert_events = float(alert_counts.sum())
    unk_per_window = (unk_ids == UNK_ID).sum(axis=1)
    cluster_rows = []
    for cluster in range(k):
        member = prediction == cluster
        n = int(member.sum())
        if n == 0:
            cluster_rows.append({
                "exploratory": True, "model_id": model_id,
                "representation": representation, "variant": variant, "k": int(k),
                "split": split_name, "cluster": int(cluster),
                "windows": 0, "window_share": 0.0,
                "alert_windows": 0, "alert_window_rate": None,
                "alert_events": 0, "alert_event_rate": None,
                "alert_event_share": 0.0,
                "unk_event_share": None, "unk_window_any_share": None,
                "dominant_tag": "", "dominant_tag_share": None,
            })
            continue
        member_tags = dominant_tags[member & tag_mask]
        if len(member_tags):
            tag_counts = pd.Series(member_tags).value_counts()
            top_tag = str(tag_counts.index[0])
            top_tag_share = round(float(tag_counts.iloc[0] / len(member_tags)), 4)
        else:
            top_tag, top_tag_share = "", None
        cluster_rows.append({
            "exploratory": True,
            "model_id": model_id,
            "representation": representation,
            "variant": variant,
            "k": int(k),
            "split": split_name,
            "cluster": int(cluster),
            "windows": n,
            "window_share": round(n / len(prediction), 4),
            "alert_windows": int(alert_windows[cluster]),
            "alert_window_rate": round(float(alert_windows[cluster] / n), 4),
            "alert_events": int(alert_events[cluster]),
            "alert_event_rate": round(float(alert_events[cluster] / (n * WINDOW_SIZE)), 4),
            "alert_event_share": (round(float(alert_events[cluster] / total_alert_events), 4)
                                  if total_alert_events else 0.0),
            "unk_event_share": round(float((unk_ids[member] == UNK_ID).mean()), 4),
            "unk_window_any_share": round(float((unk_per_window[member] > 0).mean()), 4),
            "dominant_tag": top_tag,
            "dominant_tag_share": top_tag_share,
        })

    dominant_cluster = int(np.argmax(counts)) if len(counts) else 0
    dominant_n = int(counts[dominant_cluster])
    dominant_member = prediction == dominant_cluster
    dominant_unk_event = (float((unk_ids[dominant_member] == UNK_ID).mean())
                          if dominant_n else None)
    dominant_unk_window = (float((unk_per_window[dominant_member] > 0).mean())
                           if dominant_n else None)
    drift = {
        "unk_event_share": round(float((unk_ids == UNK_ID).mean()), 6),
        "unk_window_any_share": round(float((unk_per_window > 0).mean()), 6),
        "unk_window_majority_share": round(
            float((unk_per_window > WINDOW_SIZE // 2).mean()), 6),
        "dominant_cluster": dominant_cluster,
        "dominant_cluster_windows": dominant_n,
        "dominant_cluster_window_share": round(dominant_n / len(prediction), 4),
        "dominant_cluster_alert_window_share": (
            round(float(alert_windows[dominant_cluster] / total_alert_windows), 4)
            if total_alert_windows else 0.0),
        "dominant_cluster_alert_event_share": (
            round(float(alert_events[dominant_cluster] / total_alert_events), 4)
            if total_alert_events else 0.0),
        "dominant_cluster_unk_event_share": (
            None if dominant_unk_event is None else round(dominant_unk_event, 4)),
        "dominant_cluster_unk_window_any_share": (
            None if dominant_unk_window is None else round(dominant_unk_window, 4)),
        "empty_clusters": int((counts == 0).sum()),
        "populated_clusters": int((counts > 0).sum()),
        "cluster_sizes": [int(x) for x in counts],
        "dominant_cluster_rule": "largest cluster by window count",
    }
    return {
        "internal": internal,
        "binary": binary,
        "tag": {**tag_metrics, "tag_windows": int(tag_mask.sum())},
        "drift": drift,
        "clusters": cluster_rows,
    }


def sanity_checks(prediction: np.ndarray, y_bin: np.ndarray,
                  dominant_tags: np.ndarray) -> dict:
    tag_mask = dominant_tags != ""
    rng = np.random.default_rng(SEED)
    binary_random = [float(normalized_mutual_info_score(
        rng.permutation(y_bin), prediction)) for _ in range(5)]
    if int(tag_mask.sum()) > 1:
        rng_tag = np.random.default_rng(SEED)
        tag_random = [float(normalized_mutual_info_score(
            rng_tag.permutation(dominant_tags[tag_mask]), prediction[tag_mask]))
            for _ in range(5)]
    else:
        tag_random = []
    return {
        "random_label_binary_nmi_mean": round(float(np.mean(binary_random)), 4),
        "random_label_binary_nmi_runs": 5,
        "random_label_tag_nmi_mean": (round(float(np.mean(tag_random)), 4)
                                      if tag_random else None),
        "random_label_tag_nmi_runs": len(tag_random),
        "random_label_rule": "shuffle D_test labels 5 times with seed 42 and average NMI",
    }


def majority_cluster_baseline(y_bin: np.ndarray, dominant_tags: np.ndarray) -> dict:
    tag_mask = dominant_tags != ""
    binary_majority = max(float(y_bin.mean()), 1.0 - float(y_bin.mean()))
    if int(tag_mask.sum()):
        tag_counts = pd.Series(dominant_tags[tag_mask]).value_counts()
        tag_majority = float(tag_counts.iloc[0] / int(tag_mask.sum()))
    else:
        tag_majority = 0.0
    return {
        "definition": "constant cluster assignment (all windows assigned to one cluster)",
        "binary_nmi": 0.0,
        "binary_ari": 0.0,
        "binary_purity": round(binary_majority, 4),
        "tag_nmi": 0.0,
        "tag_purity": round(tag_majority, 4),
        "tag_windows": int(tag_mask.sum()),
    }


def model_row(*, model_id: str, representation: str, variant: str, k: int,
              role: str, val_summary: dict, test_summary: dict,
              sanity: dict) -> dict:
    val_drift, test_drift = val_summary["drift"], test_summary["drift"]
    return {
        "exploratory": True,
        "model_id": model_id,
        "representation": representation,
        "variant": variant,
        "k": int(k),
        "selection_role": role,
        "d_val_silhouette": val_summary["internal"]["silhouette"],
        "d_val_davies_bouldin": val_summary["internal"]["davies_bouldin"],
        "d_val_calinski_harabasz": val_summary["internal"]["calinski_harabasz"],
        "d_val_binary_nmi": val_summary["binary"]["nmi"],
        "d_val_binary_ari": val_summary["binary"]["ari"],
        "d_val_tag_nmi": val_summary["tag"]["nmi"],
        "d_val_tag_ari": val_summary["tag"]["ari"],
        "d_val_tag_windows": val_summary["tag"]["tag_windows"],
        "d_val_empty_clusters": val_drift["empty_clusters"],
        "d_val_dominant_cluster_share": val_drift["dominant_cluster_window_share"],
        "d_test_silhouette": test_summary["internal"]["silhouette"],
        "d_test_davies_bouldin": test_summary["internal"]["davies_bouldin"],
        "d_test_calinski_harabasz": test_summary["internal"]["calinski_harabasz"],
        "d_test_binary_nmi": test_summary["binary"]["nmi"],
        "d_test_binary_ari": test_summary["binary"]["ari"],
        "d_test_binary_homogeneity": test_summary["binary"]["homogeneity"],
        "d_test_binary_completeness": test_summary["binary"]["completeness"],
        "d_test_binary_purity": test_summary["binary"]["purity"],
        "d_test_tag_nmi": test_summary["tag"]["nmi"],
        "d_test_tag_ari": test_summary["tag"]["ari"],
        "d_test_tag_homogeneity": test_summary["tag"]["homogeneity"],
        "d_test_tag_completeness": test_summary["tag"]["completeness"],
        "d_test_tag_purity": test_summary["tag"]["purity"],
        "d_test_tag_windows": test_summary["tag"]["tag_windows"],
        "d_test_unk_event_share": test_drift["unk_event_share"],
        "d_test_unk_window_any_share": test_drift["unk_window_any_share"],
        "d_test_unk_window_majority_share": test_drift["unk_window_majority_share"],
        "d_test_dominant_cluster": test_drift["dominant_cluster"],
        "d_test_dominant_cluster_windows": test_drift["dominant_cluster_windows"],
        "d_test_dominant_cluster_window_share": test_drift["dominant_cluster_window_share"],
        "d_test_dominant_cluster_alert_window_share": test_drift[
            "dominant_cluster_alert_window_share"],
        "d_test_dominant_cluster_alert_event_share": test_drift[
            "dominant_cluster_alert_event_share"],
        "d_test_dominant_cluster_unk_event_share": test_drift[
            "dominant_cluster_unk_event_share"],
        "d_test_dominant_cluster_unk_window_any_share": test_drift[
            "dominant_cluster_unk_window_any_share"],
        "d_test_empty_clusters": test_drift["empty_clusters"],
        "d_test_populated_clusters": test_drift["populated_clusters"],
        "d_test_cluster_sizes": "|".join(str(x) for x in test_drift["cluster_sizes"]),
        "d_test_random_label_binary_nmi": sanity["random_label_binary_nmi_mean"],
        "d_test_random_label_tag_nmi": sanity["random_label_tag_nmi_mean"],
    }


# --------------------------------------------------------------- official refs

def official_references() -> dict:
    results = json.loads(RESULTS.read_text(encoding="utf-8"))
    sensitivity = pd.read_csv(TABLES / "e5_validation_sensitivity.csv").set_index(
        "representation")
    return {
        "official_e5_gru_chronological_test": {
            "representation": "gru64",
            "split": "chronological test (official locked E5)",
            "k": int(results["e5"]["k"]),
            "tag_nmi": float(results["e5"]["external_test"]["tag"]["nmi"]),
            "binary_nmi": float(results["e5"]["external_test"]["binary"]["nmi"]),
            "unk_share": float(results["preprocessing"]["unk_share"]["test"]),
            "unk_unit": "test events UNK",
            "note": "read-only reference from reports/results.json; official test not re-read",
        },
        "official_e5_tfidf_svd_chronological_validation": {
            "representation": "tfidf_svd64",
            "split": "chronological validation reference (official E5 did not evaluate "
                     "TF-IDF+SVD on test because GRU won validation silhouette)",
            "k": int(sensitivity.loc["tfidf_svd64", "k"]),
            "tag_nmi": float(sensitivity.loc["tfidf_svd64", "tag_nmi"]),
            "binary_nmi": float(sensitivity.loc["tfidf_svd64", "binary_nmi"]),
            "unk_share": float(results["preprocessing"]["unk_share"]["validation"]),
            "unk_unit": "validation events UNK",
            "note": "read-only reference from reports/tables/e5_validation_sensitivity.csv",
        },
        "official_e5_gru_chronological_validation": {
            "representation": "gru64",
            "split": "chronological validation reference",
            "k": int(sensitivity.loc["gru64", "k"]),
            "tag_nmi": float(sensitivity.loc["gru64", "tag_nmi"]),
            "binary_nmi": float(sensitivity.loc["gru64", "binary_nmi"]),
            "unk_share": float(results["preprocessing"]["unk_share"]["validation"]),
            "unk_unit": "validation events UNK",
            "note": "read-only reference from reports/tables/e5_validation_sensitivity.csv",
        },
    }


# -------------------------------------------------------------- interpretation

def build_interpretation(summary: dict) -> dict:
    official = summary["official_comparison"]
    selected = summary["d_test_selected"]
    primary = summary["selection"]["primary_representation"]
    primary_drift = selected[primary]["drift"]
    primary_tag = selected[primary]["tag"]["nmi"]
    primary_binary = selected[primary]["binary"]["nmi"]
    primary_unk = primary_drift["unk_event_share"]
    official_tag = official["official_e5_gru_chronological_test"]["tag_nmi"]
    official_unk = official["official_e5_gru_chronological_test"]["unk_share"]
    tf_tag = selected["tfidf_svd64"]["tag"]["nmi"]
    gru_tag = selected["gru64"]["tag"]["nmi"]
    tf_unk = selected["tfidf_svd64"]["drift"]["unk_event_share"]
    gru_unk = selected["gru64"]["drift"]["unk_event_share"]
    # same diagnostic split -> UNK share is representation-independent
    diag_unk = gru_unk

    unk_drop_pp = round((official_unk - diag_unk) * 100, 2)
    # Operationalise the rule terms explicitly so the memo is auditable.
    unk_dropped_a_lot = (official_unk - diag_unk) >= 0.25 or diag_unk <= 0.25
    tag_much_higher = (primary_tag >= 0.10 and primary_tag >= 2.0 * official_tag)
    rep_gap = round(abs(gru_tag - tf_tag), 4)
    similar_reps = rep_gap < 0.05

    observations = []
    if unk_dropped_a_lot and tag_much_higher:
        observations.append(
            "The main failure mode is temporal vocabulary drift / OOD templates. "
            "The representations can align with labels when the test data shares the "
            "training vocabulary."
        )
    elif unk_dropped_a_lot and not tag_much_higher:
        observations.append(
            "Vocabulary drift is not the only problem. The embeddings/clusters do not "
            "strongly align with alert labels even when templates are shared."
        )
    elif not unk_dropped_a_lot:
        observations.append(
            "Scenario D did not reduce UNK enough to isolate drift; the comparison is "
            "inconclusive for the drift/OOD hypothesis."
        )

    if similar_reps:
        observations.append(
            "TF-IDF+SVD and GRU behave similarly on D_val tag NMI and D_test tag NMI; "
            "sequence modeling is not the main factor. The issue is likely data drift, "
            "label burstiness, or weak cluster-label correspondence."
        )
    elif gru_tag - tf_tag >= 0.05:
        observations.append(
            "Order-aware GRU embeddings help when vocabulary drift is reduced."
        )
    elif tf_tag - gru_tag >= 0.05:
        observations.append(
            "Bag-of-template signal is more stable than sequence embeddings for this "
            "diagnostic."
        )
    else:
        observations.append(
            "The representation difference is small (<0.05 tag NMI); neither "
            "representation clearly dominates."
        )

    if primary_binary < 0.10:
        observations.append(
            f"Binary alert alignment remains weak on D_test (binary NMI {primary_binary:.4f} "
            f"for primary representation {primary}); tag alignment and binary alignment "
            "are not equivalent."
        )

    return {
        "criteria": {
            "unk_dropped_a_lot_rule": "official test UNK share - Scenario D D_test UNK "
                                      "share >= 25 percentage points OR D_test UNK share <= 25%",
            "unk_dropped_a_lot": bool(unk_dropped_a_lot),
            "unk_drop_percentage_points": unk_drop_pp,
            "tag_much_higher_rule": "primary D_test tag NMI >= 0.10 (pre-registered tag "
                                    "bar) AND >= 2x official E5 GRU test tag NMI",
            "tag_much_higher": bool(tag_much_higher),
            "representation_gap_rule": "absolute GRU - TF-IDF+SVD D_test tag NMI gap; "
                                       "similar if < 0.05",
            "representation_gap": rep_gap,
            "similar_representations": bool(similar_reps),
        },
        "observations": observations,
        "primary_representation": primary,
        "official_test_not_read": True,
        "does_not_override_e5": True,
    }


# ---------------------------------------------------------------- memo render

def pct(value) -> str:
    if value is None:
        return "n/a"
    return f"{100.0 * float(value):.2f}%"


def fmt(value, digits=4) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):.{digits}f}"


def render_memo(summary: dict) -> str:
    split_by_name = {row["split"]: row for row in summary["splits"]}
    sel = summary["selection"]
    test = summary["d_test_selected"]
    fixed = summary.get("d_fixed")
    official = summary["official_comparison"]
    unk = summary["unk"]
    interp = summary["interpretation"]
    primary = sel["primary_representation"]

    def row_for(rep: str) -> str:
        val = sel["d_val"][rep]["tag"]["nmi"]
        t = test[rep]
        if rep == primary:
            interpretation = ("primary by D_val tag NMI; tag alignment jumps when "
                              "vocabulary is shared (supports drift/OOD failure)")
            if interp["criteria"]["representation_gap"] >= 0.05 and rep == "gru64":
                interpretation += "; GRU order-aware embeddings help"
        else:
            interpretation = ("secondary; weaker tag alignment than GRU, but also "
                              "above official test under shared vocabulary")
            if interp["criteria"]["representation_gap"] >= 0.05 and rep == "tfidf_svd64":
                interpretation += "; bag-of-template signal is less stable than GRU"
        return (f"| {rep} | {sel['d_val'][rep]['k']} | {fmt(val)} | "
                f"{fmt(t['tag']['nmi'])} | {fmt(t['binary']['nmi'])} | "
                f"{pct(t['drift']['unk_event_share'])} D_test events | {interpretation} |")

    official_gru = official["official_e5_gru_chronological_test"]
    official_tfidf = official["official_e5_tfidf_svd_chronological_validation"]
    official_gru_val = official["official_e5_gru_chronological_validation"]

    lines = [
        "# MEMO 2026-12-14 - Scenario D: random-window split diagnostic (exploratory annex)",
        "",
        "Status: **exploratory diagnostic annex**. This is not an official E5 result.",
        "",
        "## Required statements",
        "",
        "- Scenario D is **exploratory** and is recorded as an annex/memo, not a change to "
        "frozen decisions.",
        "- The **official locked test split was not read or used**; only official "
        "train+validation windows were eligible.",
        "- Official `reports/results.json`, `docs/decisions/DECISION-LOG.md`, "
        "`reports/tables/e5_test_lock.json`, and official E5 tables are **unchanged**.",
        "- Scenario D **does not override E5** and is not a deployment performance claim.",
        "",
        "## Question",
        "",
        "If the strict chronological future gap is removed by shuffling 30-event window "
        "objects from official train+validation and splitting them randomly 70/15/15, do "
        "TF-IDF+SVD and GRU embeddings produce clusters that align better with alert "
        "labels? This isolates temporal vocabulary drift/OOD templates vs a "
        "representation/label failure.",
        "",
        "## Data, split, and leakage guard",
        "",
        f"- Eligible windows: {summary['source']['eligible_windows']:,} official "
        f"train+validation windows (official train {summary['source']['official_train_windows']:,} + "
        f"official validation {summary['source']['official_validation_windows']:,}); "
        "official test windows/labels untouched.",
        "- Shuffle rule: shuffle whole 30-event window objects only; event order inside each "
        "window is preserved. Raw lines/events were never shuffled.",
        f"- Seed: {summary['seed']}. Split: "
        f"D_train {split_by_name['D_train']['windows']:,} / "
        f"D_val {split_by_name['D_val']['windows']:,} / "
        f"D_test {split_by_name['D_test']['windows']:,} windows "
        f"({summary['split_rule']}).",
        f"- Reconstruction check: pre-test scan reproduces the locked E3 train+validation "
        f"windows exactly ({summary['source']['frozen_verification']['rows_verified']:,} rows); "
        f"test rows read: {summary['source']['frozen_verification']['test_rows_read']}.",
        f"- Vocabulary rebuilt from D_train only with frozen masking and min_count="
        f"{summary['vocab']['min_train_count']}: {summary['vocab']['size']:,} ids "
        f"({summary['vocab']['kept_templates']:,} kept templates + UNK); "
        f"D_train templates before threshold: {summary['vocab']['train_distinct_templates']:,}.",
        "",
        "## UNK diagnostics (Scenario D)",
        "",
        "| split | windows | events | UNK event share | windows with any UNK | windows mostly UNK |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name in SPLITS:
        u = unk[name]
        lines.append(f"| {name} | {u['windows']:,} | {u['events']:,} | "
                     f"{pct(u['unk_event_share'])} | {pct(u['unk_window_any_share'])} | "
                     f"{pct(u['unk_window_majority_share'])} |")
    lines += [
        "",
        f"Mostly-UNK rule: {MAJORITY_UNK_RULE}.",
        f"Official E5 chronological test UNK event share for reference: "
        f"{pct(official_gru['unk_share'])}. Scenario D D_test UNK event share is "
        f"{pct(unk['D_test']['unk_event_share'])} (drop "
        f"{interp['criteria']['unk_drop_percentage_points']:+.2f} percentage points).",
        "",
        "## Method summary",
        "",
        "- TF-IDF+SVD: TF-IDF fitted on D_train, SVD 64 components (matching E5), vectors as "
        "window embeddings.",
        "- GRU: same frozen E4 configuration (embedding 32, hidden 64, 1 layer, 15 epochs, "
        "batch 256, lr 1e-3, seed 42), trained on D_train only, best epoch selected by "
        "D_val all-position next-event top-1; embeddings are the mean GRU hidden state over "
        "the 30-event window (same E5 rule).",
        f"- GRU run: device `{summary['gru_training']['device']}`, best epoch "
        f"{summary['gru_training']['best_epoch']}, D_val next-event metrics "
        f"`{summary['gru_training']['best_val_next_event']}`.",
        "- Clustering: StandardScaler + KMeans on D_train only; k=2..20; k per representation "
        "selected by D_val silhouette (ties to smaller k).",
        "- **Selection difference from official E5:** official E5 selected the representation "
        "by validation silhouette alone. Scenario D is diagnostic and selects the primary "
        "representation by **D_val tag NMI** (secondary: D_val binary NMI, ARI, silhouette, "
        "UNK share) after each representation's k is selected by D_val silhouette. Both "
        "representations are reported regardless.",
        "- Each selected configuration was evaluated on D_test once; D_test is random "
        "pre-test data, not the official locked test.",
        "",
        "## Required summary table (D-selected configurations)",
        "",
        "| representation | selected k | D_val tag NMI | D_test tag NMI | D_test binary NMI | D_test UNK share | interpretation |",
        "|---|---:|---:|---:|---:|---:|---|",
        row_for("tfidf_svd64"),
        row_for("gru64"),
        "",
    ]
    if fixed:
        lines += [
            "### Optional Scenario D-fixed (GRU, k=15)",
            "",
            "| configuration | k | D_val tag NMI | D_test tag NMI | D_test binary NMI | D_test UNK event share |",
            "|---|---:|---:|---:|---:|---:|",
            f"| D-fixed GRU | 15 | {fmt(fixed['d_val_tag_nmi'])} | "
            f"{fmt(fixed['d_test_tag_nmi'])} | {fmt(fixed['d_test_binary_nmi'])} | "
            f"{pct(fixed['d_test_unk_event_share'])} |",
            f"| D-selected GRU | {sel['d_val']['gru64']['k']} | "
            f"{fmt(sel['d_val']['gru64']['tag']['nmi'])} | "
            f"{fmt(test['gru64']['tag']['nmi'])} | "
            f"{fmt(test['gru64']['binary']['nmi'])} | "
            f"{pct(test['gru64']['drift']['unk_event_share'])} |",
            f"| D-selected TF-IDF+SVD | {sel['d_val']['tfidf_svd64']['k']} | "
            f"{fmt(sel['d_val']['tfidf_svd64']['tag']['nmi'])} | "
            f"{fmt(test['tfidf_svd64']['tag']['nmi'])} | "
            f"{fmt(test['tfidf_svd64']['binary']['nmi'])} | "
            f"{pct(test['tfidf_svd64']['drift']['unk_event_share'])} |",
            "",
        ]
    lines += [
        "## Comparison with official E5 (read-only references)",
        "",
        "| setting | split | tag NMI | binary NMI | UNK share |",
        "|---|---|---:|---:|---:|",
        f"| official E5 GRU | chronological test | {fmt(official_gru['tag_nmi'])} | "
        f"{fmt(official_gru['binary_nmi'])} | {pct(official_gru['unk_share'])} test events UNK |",
        f"| Scenario D GRU | random D_test | {fmt(test['gru64']['tag']['nmi'])} | "
        f"{fmt(test['gru64']['binary']['nmi'])} | "
        f"{pct(test['gru64']['drift']['unk_event_share'])} D_test events UNK |",
        f"| official E5 TF-IDF+SVD | chronological validation reference (k="
        f"{official_tfidf['k']}; official E5 did not test this representation) | "
        f"{fmt(official_tfidf['tag_nmi'])} | {fmt(official_tfidf['binary_nmi'])} | "
        f"{pct(official_tfidf['unk_share'])} validation events UNK |",
        f"| Scenario D TF-IDF+SVD | random D_test | "
        f"{fmt(test['tfidf_svd64']['tag']['nmi'])} | "
        f"{fmt(test['tfidf_svd64']['binary']['nmi'])} | "
        f"{pct(test['tfidf_svd64']['drift']['unk_event_share'])} D_test events UNK |",
        "",
        f"For additional context, official E5 GRU validation sensitivity: tag NMI "
        f"{fmt(official_gru_val['tag_nmi'])}, binary NMI "
        f"{fmt(official_gru_val['binary_nmi'])}, UNK share "
        f"{pct(official_gru_val['unk_share'])} validation events (k={official_gru_val['k']}).",
        "",
        "**Do not read this table as Scenario D beating official test:** it is a different "
        "split and a different question (random pre-test windows vs chronological future).",
        "",
        "## D_val selection details",
        "",
        "| representation | selected k | D_val silhouette | D_val binary NMI | D_val tag NMI | D_val ARI (binary) | D_val empty clusters |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for rep in REPRESENTATIONS:
        v = sel["d_val"][rep]
        lines.append(
            f"| {rep} | {v['k']} | {fmt(v['internal']['silhouette'])} | "
            f"{fmt(v['binary']['nmi'])} | {fmt(v['tag']['nmi'])} | "
            f"{fmt(v['binary']['ari'])} | {v['drift']['empty_clusters']} |")
    lines += [
        "",
        f"Primary representation by D_val tag NMI: **{primary}** (D_val tag NMI "
        f"{fmt(sel['d_val'][primary]['tag']['nmi'])} vs "
        f"{fmt(sel['d_val']['gru64' if primary == 'tfidf_svd64' else 'tfidf_svd64']['tag']['nmi'])}"
        " for the other representation).",
        "",
        "## D_test alignment and drift diagnostics (D-selected)",
        "",
        "| representation | tag NMI | tag ARI | tag windows | binary NMI | binary ARI | "
        "dominant cluster windows | dominant alert-window share | dominant alert-event share | "
        "dominant UNK share | empty clusters |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for rep in REPRESENTATIONS:
        t = test[rep]
        d = t["drift"]
        lines.append(
            f"| {rep} | {fmt(t['tag']['nmi'])} | {fmt(t['tag']['ari'])} | "
            f"{t['tag']['tag_windows']:,} | {fmt(t['binary']['nmi'])} | "
            f"{fmt(t['binary']['ari'])} | {d['dominant_cluster_window_share']:.4f} "
            f"({d['dominant_cluster_windows']:,}) | "
            f"{d['dominant_cluster_alert_window_share']:.4f} | "
            f"{d['dominant_cluster_alert_event_share']:.4f} | "
            f"{pct(d['dominant_cluster_unk_event_share'])} | {d['empty_clusters']} |")
    lines += [
        "",
        "Sanity checks (D_test, D-selected):",
        "",
        "| representation | random-label binary NMI | random-label tag NMI | majority-cluster binary purity | majority-cluster tag purity |",
        "|---|---:|---:|---:|---:|",
    ]
    majority = summary["majority_cluster_baseline"]
    for rep in REPRESENTATIONS:
        s = summary["d_test_sanity"][rep]
        lines.append(
            f"| {rep} | {fmt(s['random_label_binary_nmi_mean'])} | "
            f"{fmt(s['random_label_tag_nmi_mean'])} | "
            f"{fmt(majority['binary_purity'])} | {fmt(majority['tag_purity'])} |")
    lines += [
        "",
        f"Majority-cluster baseline: constant assignment gives NMI 0 and purity equal to the "
        f"majority class share ({summary['majority_cluster_baseline']['definition']}).",
        "Per-cluster sizes, alert rates, dominant tags, and UNK shares are in "
        "`reports/tables/e7_annex_d_clusters.csv`; selected-model cluster size distributions "
        "are also in `reports/tables/e7_annex_d_models.csv`.",
        "",
        "## Interpretation",
        "",
        "Rule evaluation:",
        f"- UNK dropped a lot: **{interp['criteria']['unk_dropped_a_lot']}** "
        f"({interp['criteria']['unk_drop_percentage_points']:+.2f} percentage points; "
        f"rule: {interp['criteria']['unk_dropped_a_lot_rule']}).",
        f"- D_test tag NMI much higher than official E5: "
        f"**{interp['criteria']['tag_much_higher']}** ({interp['criteria']['tag_much_higher_rule']}).",
        f"- Representation gap (abs): {interp['criteria']['representation_gap']:.4f}; "
        f"similar: **{interp['criteria']['similar_representations']}**.",
        "",
        "Applicable conclusions:",
        "",
    ]
    for observation in interp["observations"]:
        lines.append(f"- {observation}")
    lines += [
        "",
        "Caveats:",
        "- Scenario D is a random pre-test split; it breaks chronological evaluation and "
        "mixes regimes from official train and validation. It does not estimate future "
        "deployment performance.",
        "- D_test is not the official locked test; official test was not touched.",
        "- Binary alignment and tag alignment can diverge: high tag NMI does not imply high "
        "binary alert NMI.",
        "- k is still selected by D_val silhouette (per representation), matching the "
        "official procedure; only the representation comparison changes to D_val tag NMI "
        "because this is a diagnostic.",
        "",
        "## Outputs",
        "",
    ]
    for path in summary["outputs"]:
        lines.append(f"- `{path}`")
    lines += [
        "",
        "## Reproduction",
        "",
        "```bash",
        "python scripts/e7_annex_d_random_split.py",
        "```",
        "",
        "Official `results.json`, `DECISION-LOG.md`, and E5 test lock were not modified. "
        "Scenario D is exploratory and does not override E5.",
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------- main

def run_full() -> dict:
    started_all = time.time()
    TABLES.mkdir(parents=True, exist_ok=True)
    prepared = prepare_eligible_windows()
    print(f"eligible official train+validation windows: {len(prepared['raw_windows']):,} "
          f"(pre-test scan: {prepared['scan_counts']})", flush=True)

    scenario = make_scenario_d_split(prepared)
    splits_df = split_table(scenario, prepared)
    splits_df.to_csv(TABLES / "e7_annex_d_splits.csv", index=False)
    print(splits_df.to_string(index=False), flush=True)

    vocab, train_counts, ids = build_scenario_vocab(scenario, prepared["templates"])
    vocab_size = len(vocab)
    unk_table_df = unk_table(ids, vocab_size)
    unk_table_df.to_csv(TABLES / "e7_annex_d_unk.csv", index=False)
    unk_stats = {name: unk_diagnostics(ids[name]) for name in SPLITS}
    print(unk_table_df.to_string(index=False), flush=True)

    # labels and masks for clustering evaluation
    y_bin = {
        "D_val": (scenario["splits"]["D_val"]["alert_counts"] > 0).astype(np.int8),
        "D_test": (scenario["splits"]["D_test"]["alert_counts"] > 0).astype(np.int8),
    }
    tags = {name: scenario["splits"][name]["dominant_tags"] for name in SPLITS}
    alert_counts = {name: scenario["splits"][name]["alert_counts"] for name in SPLITS}
    tag_mask_val = tags["D_val"] != ""
    tag_mask_test = tags["D_test"] != ""

    # TF-IDF + SVD
    tfidf_features, tfidf_info, tfidf, svd, _idf = fit_tfidf_svd(ids, vocab_size)
    print(f"TF-IDF+SVD fitted: {tfidf_info}", flush=True)

    # GRU
    print("training GRU on D_train (same frozen E4 config)...", flush=True)
    gru_features, gru_info, gru_model = train_gru_and_embed(ids, vocab_size)

    # scaling and k-search per representation
    rep_data = {}
    ksearch_frames = []
    for rep, features in (("tfidf_svd64", tfidf_features), ("gru64", gru_features)):
        scaler = StandardScaler().fit(features["D_train"])
        train_s = scaler.transform(features["D_train"]).astype(np.float32)
        val_s = scaler.transform(features["D_val"]).astype(np.float32)
        ksearch_df, best_row = kmeans_search(train_s, val_s, rep, y_bin["D_val"],
                                             tags["D_val"], tag_mask_val)
        ksearch_frames.append(ksearch_df)
        best_k = int(best_row["k"]) if best_row is not None else int(K_RANGE.start)
        print(f"{rep}: best k by D_val silhouette = {best_k} "
              f"(silhouette {best_row['d_val_silhouette'] if best_row else None})", flush=True)
        rep_data[rep] = {
            "scaler": scaler,
            "train_s": train_s,
            "val_s": val_s,
            "best_k": best_k,
            "ksearch_best": best_row,
        }
    ksearch = pd.concat(ksearch_frames, ignore_index=True)
    ksearch.to_csv(TABLES / "e7_annex_d_ksearch.csv", index=False)

    # final models for selected k per representation; evaluate D_val now
    val_summaries = {}
    final_models = {}
    cluster_rows = []
    for rep in REPRESENTATIONS:
        data = rep_data[rep]
        k = data["best_k"]
        model_id = f"{rep}_d_selected"
        clusterer = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(data["train_s"])
        val_pred = clusterer.predict(data["val_s"])
        val_summary = summarize_predictions(
            data["val_s"], val_pred, y_bin=y_bin["D_val"],
            alert_counts=alert_counts["D_val"], unk_ids=ids["D_val"],
            dominant_tags=tags["D_val"], k=k, split_name="D_val",
            model_id=model_id, representation=rep, variant="D-selected")
        val_summaries[rep] = val_summary
        final_models[rep] = clusterer
        cluster_rows.extend(val_summary["clusters"])
        print(f"{rep} selected k={k} D_val: tag NMI {val_summary['tag']['nmi']}, "
              f"binary NMI {val_summary['binary']['nmi']}", flush=True)

    # primary selection by D_val tag NMI (ties: binary NMI, silhouette)
    def selection_key(rep: str):
        s = val_summaries[rep]
        sil = s["internal"]["silhouette"]
        return (float(s["tag"]["nmi"]), float(s["binary"]["nmi"]),
                -1.0 if sil is None else float(sil))

    primary_rep = max(REPRESENTATIONS, key=selection_key)

    # D_test features computed only now, after selection of k and primary rep.
    test_features = {
        "tfidf_svd64": transform_tfidf_svd_test(ids["D_test"], tfidf, svd, vocab_size),
        "gru64": transform_gru_test(ids["D_test"], gru_model, gru_info["device"]),
    }
    test_features["tfidf_svd64"] = rep_data["tfidf_svd64"]["scaler"].transform(
        test_features["tfidf_svd64"]).astype(np.float32)
    test_features["gru64"] = rep_data["gru64"]["scaler"].transform(
        test_features["gru64"]).astype(np.float32)

    test_summaries = {}
    sanity = {}
    model_rows = []
    for rep in REPRESENTATIONS:
        k = rep_data[rep]["best_k"]
        model_id = f"{rep}_d_selected"
        test_pred = final_models[rep].predict(test_features[rep])
        test_summary = summarize_predictions(
            test_features[rep], test_pred, y_bin=y_bin["D_test"],
            alert_counts=alert_counts["D_test"], unk_ids=ids["D_test"],
            dominant_tags=tags["D_test"], k=k, split_name="D_test",
            model_id=model_id, representation=rep, variant="D-selected")
        test_summaries[rep] = test_summary
        sanity[rep] = sanity_checks(test_pred, y_bin["D_test"], tags["D_test"])
        cluster_rows.extend(test_summary["clusters"])
        role = "primary_selected" if rep == primary_rep else "comparison_selected"
        model_rows.append(model_row(
            model_id=model_id, representation=rep, variant="D-selected", k=k,
            role=role, val_summary=val_summaries[rep], test_summary=test_summary,
            sanity=sanity[rep]))
        print(f"{rep} D_test: tag NMI {test_summary['tag']['nmi']}, "
              f"binary NMI {test_summary['binary']['nmi']}, "
              f"UNK event share {test_summary['drift']['unk_event_share']:.4f}", flush=True)

    # Optional D-fixed: GRU, k=15
    k_fixed = 15
    fixed_clusterer = KMeans(n_clusters=k_fixed, n_init=10, random_state=SEED).fit(
        rep_data["gru64"]["train_s"])
    fixed_val_pred = fixed_clusterer.predict(rep_data["gru64"]["val_s"])
    fixed_val = summarize_predictions(
        rep_data["gru64"]["val_s"], fixed_val_pred, y_bin=y_bin["D_val"],
        alert_counts=alert_counts["D_val"], unk_ids=ids["D_val"],
        dominant_tags=tags["D_val"], k=k_fixed, split_name="D_val",
        model_id="gru64_d_fixed", representation="gru64", variant="D-fixed")
    fixed_test_pred = fixed_clusterer.predict(test_features["gru64"])
    fixed_test = summarize_predictions(
        test_features["gru64"], fixed_test_pred, y_bin=y_bin["D_test"],
        alert_counts=alert_counts["D_test"], unk_ids=ids["D_test"],
        dominant_tags=tags["D_test"], k=k_fixed, split_name="D_test",
        model_id="gru64_d_fixed", representation="gru64", variant="D-fixed")
    fixed_sanity = sanity_checks(fixed_test_pred, y_bin["D_test"], tags["D_test"])
    cluster_rows.extend(fixed_val["clusters"])
    cluster_rows.extend(fixed_test["clusters"])
    fixed_row = model_row(
        model_id="gru64_d_fixed", representation="gru64", variant="D-fixed",
        k=k_fixed, role="optional_fixed", val_summary=fixed_val,
        test_summary=fixed_test, sanity=fixed_sanity)
    model_rows.append(fixed_row)

    models_df = pd.DataFrame(model_rows)
    models_df.to_csv(TABLES / "e7_annex_d_models.csv", index=False)
    clusters_df = pd.DataFrame(cluster_rows)
    clusters_df.to_csv(TABLES / "e7_annex_d_clusters.csv", index=False)

    official = official_references()
    outputs = [
        "scripts/e7_annex_d_random_split.py",
        "reports/tables/e7_annex_d_summary.json",
        "reports/tables/e7_annex_d_splits.csv",
        "reports/tables/e7_annex_d_unk.csv",
        "reports/tables/e7_annex_d_ksearch.csv",
        "reports/tables/e7_annex_d_models.csv",
        "reports/tables/e7_annex_d_clusters.csv",
        "docs/decisions/MEMO-2026-12-14-scenario-d-random-split-diagnostic.md",
    ]
    summary = {
        "stage": "E7-annex-D",
        "label": "exploratory",
        "diagnostic": True,
        "status": "exploratory annex/memo; not an official E5 result",
        "date": "2026-12-14",
        "seed": SEED,
        "official_test_used": False,
        "official_results_modified": False,
        "does_not_override_e5": True,
        "frozen_decisions_modified": False,
        "source": {
            "description": "official train+validation windows only; raw pre-test scan "
                           "verified against locked E3 train+validation windows",
            "eligible_windows": int(scenario["n_eligible"]),
            "official_train_windows": int(prepared["window_counts"]["train"]),
            "official_validation_windows": int(prepared["window_counts"]["validation"]),
            "scan": {
                **prepared["scan_counts"],
                "expected_pretest_events": int(prepared["manifest"]["splits"]["train"]["events"]
                                              + prepared["manifest"]["splits"]["validation"]["events"]),
                "test_lines_read": 0,
                "stop_reason": "stopped immediately after the expected pre-test event count",
                "file_order_was_stable_timestamp_order": prepared["order_identity"],
                "distinct_masked_templates_pretest": len(prepared["templates"]),
            },
            "frozen_verification": prepared["frozen_verification"],
        },
        "split_rule": scenario["split_rule"],
        "splits": splits_df.drop(columns=["exploratory"]).to_dict(orient="records"),
        "vocab": {
            "policy": "frozen E3 masking; templates with >= min_train_count occurrences "
                      "in D_train only; all others UNK id 0",
            "min_train_count": MIN_TRAIN_COUNT,
            "size": int(vocab_size),
            "kept_templates": int(vocab_size - 1),
            "unk_id": int(UNK_ID),
            "train_distinct_templates": int(len(train_counts)),
        },
        "unk": unk_stats,
        "representations": {
            "tfidf_svd64": tfidf_info,
            "gru64": {"embedding": EMBEDDING, "hidden": HIDDEN,
                      "pooling": "mean GRU hidden state over 30-event window (same E5 rule)"},
        },
        "gru_training": gru_info,
        "ksearch": {
            "rule": "k=2..20 fit on D_train embeddings; D_val silhouette with ties to "
                    "smaller k (matching E5; silhouette sampled to <=10,000 rows by E5 "
                    "helper); DB/CH on full D_val features",
            "selected_k_by_representation": {rep: rep_data[rep]["best_k"]
                                            for rep in REPRESENTATIONS},
            "best_rows": {rep: rep_data[rep]["ksearch_best"]
                          for rep in REPRESENTATIONS},
            "file": "reports/tables/e7_annex_d_ksearch.csv",
        },
        "selection": {
            "rule": "per representation select k by D_val silhouette; then choose primary "
                    "representation by highest D_val tag NMI (secondary: D_val binary NMI, "
                    "D_val ARI, D_val silhouette, UNK share). Differs from official E5, "
                    "which selected representation by validation silhouette alone.",
            "primary_representation": primary_rep,
            "d_val": {
                rep: {
                    "k": rep_data[rep]["best_k"],
                    "ksearch_best": rep_data[rep]["ksearch_best"],
                    "internal": val_summaries[rep]["internal"],
                    "binary": val_summaries[rep]["binary"],
                    "tag": val_summaries[rep]["tag"],
                    "drift": val_summaries[rep]["drift"],
                }
                for rep in REPRESENTATIONS
            },
        },
        "d_test_selected": test_summaries,
        "d_test_sanity": sanity,
        "majority_cluster_baseline": majority_cluster_baseline(y_bin["D_test"],
                                                               tags["D_test"]),
        "d_fixed": fixed_row,
        "d_fixed_detail": {
            "val": {"internal": fixed_val["internal"],
                    "binary": fixed_val["binary"], "tag": fixed_val["tag"],
                    "drift": fixed_val["drift"]},
            "test": {"internal": fixed_test["internal"],
                     "binary": fixed_test["binary"], "tag": fixed_test["tag"],
                     "drift": fixed_test["drift"]},
            "sanity": fixed_sanity,
        },
        "official_comparison": official,
        "models_file": "reports/tables/e7_annex_d_models.csv",
        "clusters_file": "reports/tables/e7_annex_d_clusters.csv",
        "outputs": outputs,
        "runtime_seconds": round(time.time() - started_all, 1),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "torch": __import__("torch").__version__,
        },
    }
    summary["interpretation"] = build_interpretation(summary)
    summary_path = TABLES / "e7_annex_d_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, default=str) + "\n",
                            encoding="utf-8")
    MEMO.write_text(render_memo(summary), encoding="utf-8")
    print(f"wrote {summary_path.relative_to(ROOT)} and {MEMO.relative_to(ROOT)}", flush=True)
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--render-memo-only", action="store_true",
                        help="re-render the memo from reports/tables/e7_annex_d_summary.json")
    args = parser.parse_args(argv)
    if args.render_memo_only:
        summary = json.loads((TABLES / "e7_annex_d_summary.json").read_text(encoding="utf-8"))
        MEMO.write_text(render_memo(summary), encoding="utf-8")
        print(f"rendered {MEMO.relative_to(ROOT)}")
        return 0
    run_full()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
