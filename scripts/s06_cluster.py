"""Fit leakage-safe clusters, compare representations, and write S06 artifacts."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.cluster import HDBSCAN
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.metrics import normalized_mutual_info_score
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import TruncatedSVD

from bgllog.clustering import (choose_best_deep, choose_k, enrich_cluster_profiles,
                               event_count_matrix, external_metrics, fit_kmeans,
                               format_cluster_label, internal_metrics, load_cluster_names,
                               stratified_sample_indices)
from bgllog.io import REPO_ROOT, load_config


def _savefig(fig, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _load_features(name: str, splits: dict[str, np.ndarray], vocab_size: int, cfg: dict,
                   sample: bool) -> tuple[dict[str, object], dict]:
    if name in ("bow", "tfidf_svd"):
        counts = {split: event_count_matrix(windows, vocab_size) for split, windows in splits.items()}
        if name == "bow":
            return counts, {"kind": "bow"}
        transformer = TfidfTransformer(norm="l2", use_idf=True)
        train_tfidf = transformer.fit_transform(counts["train"])
        dims = min(int(cfg["clustering"]["svd_dims"]), counts["train"].shape[1] - 1, len(splits["train"]) - 1)
        reducer = TruncatedSVD(n_components=dims, n_iter=7, random_state=cfg["seed"])
        train = reducer.fit_transform(train_tfidf).astype(np.float32)
        val = reducer.transform(transformer.transform(counts["val"])).astype(np.float32)
        test = reducer.transform(transformer.transform(counts["test"])).astype(np.float32)
        return {"train": train, "val": val, "test": test}, {
            "kind": "tfidf_svd", "tfidf": transformer, "svd": reducer,
        }

    embed_root = REPO_ROOT / "artifacts" / "embeddings"
    paths = {split: embed_root / f"{name}_{split}_oov.npy" for split in splits}
    missing = [str(path) for path in paths.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError(f"{', '.join(missing)} missing; rerun scripts/s05_extract_embeddings.py --force")
    values = {split: np.asarray(np.load(paths[split], mmap_mode="r")[:len(splits[split])]) for split in splits}
    for split, array in values.items():
        if len(array) != len(splits[split]):
            raise ValueError(f"{name}/{split} OOV embeddings do not match the split size")
    scaler = StandardScaler()
    train = scaler.fit_transform(values["train"])
    val = scaler.transform(values["val"])
    test = scaler.transform(values["test"])
    return {"train": train, "val": val, "test": test}, {"kind": "scaled_oov", "scaler": scaler}


def _plot_sweep(sweep: pd.DataFrame, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    sns.lineplot(data=sweep, x="k", y="silhouette_val", hue="representation", marker="o", ax=axes[0])
    sns.lineplot(data=sweep, x="k", y="davies_bouldin_val", hue="representation", marker="o", ax=axes[1])
    axes[0].set_title("Silhouette validation")
    axes[1].set_title("Davies–Bouldin validation (lebih rendah lebih baik)")
    axes[0].set_xlabel("Jumlah cluster (k)")
    axes[1].set_xlabel("Jumlah cluster (k)")
    _savefig(fig, path)


def _profile_clusters(features_test: np.ndarray, labels: np.ndarray, windows: np.ndarray,
                      global_windows: np.ndarray, metadata: pd.DataFrame, vocab: dict,
                      templates: pd.DataFrame, raw_windows: np.ndarray | None = None) -> list[dict]:
    index_to_event = {int(index): int(event) for event, index in vocab.items()}
    event_templates = {int(row.event_id): str(row.template) for row in templates.itertuples()}
    global_counts = np.bincount(global_windows.reshape(-1), minlength=max(index_to_event, default=1) + 1)[2:].astype(float)
    global_total = global_counts.sum()
    profiles = []
    for cluster in sorted(np.unique(labels)):
        mask = labels == cluster
        member_windows = windows[mask]
        raw_member = raw_windows[mask] if raw_windows is not None else member_windows
        counts = np.bincount(member_windows.reshape(-1), minlength=len(global_counts) + 2)[2:].astype(float)
        total_events = max(counts.sum(), 1.0)
        frequencies = counts / total_events
        global_frequency = global_counts / max(global_total, 1.0)
        lift = frequencies / np.maximum(global_frequency, 1e-12)
        top_freq = np.argsort(counts)[::-1][:10]
        top_lift = np.argsort(lift)[::-1][:10]
        member_features = features_test[mask]
        centroid = member_features.mean(axis=0)
        representative_idx = np.argmin(((member_features - centroid) ** 2).sum(axis=1))
        representative = member_windows[representative_idx]
        tag_counts = metadata.loc[mask, "alert_tag"].astype(str).value_counts().head(3)
        alerts = metadata.loc[mask, "has_alert"].astype(bool)
        cluster_profile = {
            "cluster": int(cluster),
            "size": int(mask.sum()),
            "share": float(mask.mean()),
            "alert_window_rate": float(alerts.mean()),
            "unk_token_share": float((raw_member == 1).mean()),
            "unk_window_share": float((raw_member == 1).any(axis=1).mean()),
            "top_alert_tags": [{"tag": tag, "count": int(count)} for tag, count in tag_counts.items()],
            "top_events_by_frequency": [
                {"event_id": index_to_event.get(int(i + 2)), "template": event_templates.get(index_to_event.get(int(i + 2)), ""),
                 "count": int(counts[i]), "frequency": float(frequencies[i])}
                for i in top_freq if i < len(counts) and counts[i] > 0
            ],
            "top_events_by_lift": [
                {"event_id": index_to_event.get(int(i + 2)), "template": event_templates.get(index_to_event.get(int(i + 2)), ""),
                 "lift": float(lift[i]), "frequency": float(frequencies[i])}
                for i in top_lift if i < len(lift) and counts[i] > 0
            ],
            "mean_ts_start": float(metadata.loc[mask, "ts_start"].mean()),
            "representative_events": [
                {"event_id": index_to_event.get(int(token)), "template": event_templates.get(index_to_event.get(int(token)), "<PAD/UNK>")}
                for token in representative if int(token) > 1
            ],
        }
        profiles.append(cluster_profile)
    return enrich_cluster_profiles(profiles)


def _hdbscan(best_features: dict, labels: dict, cfg: dict, seed: int,
             output_path: Path, kmeans_labels: np.ndarray) -> tuple[dict, np.ndarray, np.ndarray, np.ndarray]:
    import umap

    settings = cfg["clustering"]["hdbscan"]
    rng = np.random.default_rng(seed)
    train = best_features["train"]
    count = min(int(settings["subsample"]), len(train))
    indices = stratified_sample_indices(labels["has_alert"]["train"], count, seed)
    reducer = umap.UMAP(n_components=cfg["clustering"]["umap_dims"], n_neighbors=30, min_dist=0.0,
                        metric="euclidean", random_state=seed, transform_seed=seed)
    train_umap = reducer.fit_transform(train[indices])
    clusterer = HDBSCAN(min_cluster_size=int(settings["min_cluster_size"]), metric="euclidean")
    fitted_labels = clusterer.fit_predict(train_umap)

    test_umap = reducer.transform(best_features["test"])
    finite_test = np.isfinite(test_umap).all(axis=1)
    test_labels = np.full(len(test_umap), -1, dtype=np.int32)
    if finite_test.any():
        if hasattr(clusterer, "predict"):
            test_labels[finite_test] = clusterer.predict(test_umap[finite_test])
        else:
            nearest = NearestNeighbors(n_neighbors=1, metric="euclidean").fit(train_umap)
            nearest_index = nearest.kneighbors(test_umap[finite_test], return_distance=False).ravel()
            test_labels[finite_test] = fitted_labels[nearest_index]

    noise_ratio = float(np.mean(test_labels == -1))
    metrics = {
        "representation": "best_deep",
        "algorithm": "HDBSCAN",
        "k": int(len(set(fitted_labels)) - (1 if -1 in fitted_labels else 0)),
        **internal_metrics(test_umap[finite_test], test_labels[finite_test],
                           int(cfg["clustering"]["silhouette_sample"]), seed),
        **external_metrics(test_labels, labels["has_alert"]["test"], labels["alert_tag"]["test"]),
        "noise_ratio": noise_ratio,
        "unprojectable_ratio": float(np.mean(~np.isfinite(test_umap).all(axis=1))),
        "alert_window_rate": float(np.mean(labels["has_alert"]["test"])),
        "split": "test",
        "seeds_checked": 1,
        "nmi_alert_std": 0.0,
        "ari_alert_std": 0.0,
    }

    plot_count = min(int(cfg["clustering"]["umap_plot_sample"]), len(best_features["test"]))
    plot_indices = stratified_sample_indices(labels["has_alert"]["test"], plot_count, seed)
    plot_reducer = umap.UMAP(n_components=2, n_neighbors=30, min_dist=0.0, metric="euclidean",
                             random_state=seed, transform_seed=seed)
    plot_train_count = min(int(cfg["clustering"]["umap_plot_sample"]), len(train))
    plot_train_indices = np.sort(rng.choice(len(train), plot_train_count, replace=False))
    plot_reducer.fit(train[plot_train_indices])
    coordinates = plot_reducer.transform(best_features["test"][plot_indices]).astype(np.float32)
    finite_plot = np.isfinite(coordinates).all(axis=1)
    plot_indices = plot_indices[finite_plot]
    coordinates = coordinates[finite_plot]
    np.savez_compressed(
        output_path,
        coordinates=coordinates,
        cluster=kmeans_labels[plot_indices].astype(np.int32),
        has_alert=labels["has_alert"]["test"][plot_indices],
        alert_tag=labels["alert_tag"]["test"][plot_indices].astype(str),
    )
    return metrics, test_labels, coordinates, plot_indices


def _fmt_idn(value: float, digits: int = 0) -> str:
    return f"{value:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _save_mixing_table(profiles: list[dict], path: Path) -> None:
    """Write the clusters that mix alert and normal windows, most alert windows first."""
    mixed = [p for p in profiles if 0.0 < float(p["alert_window_rate"]) < 0.5]
    mixed.sort(key=lambda p: -int(round(float(p["size"]) * float(p["alert_window_rate"]))))
    rows = []
    for profile in mixed[:5]:
        events = profile.get("top_events_by_frequency", [])[:3]
        rows.append({
            "cluster": int(profile["cluster"]),
            "cluster_name": profile.get("cluster_name", ""),
            "cluster_family": profile.get("cluster_family", ""),
            "n_windows": int(profile["size"]),
            "n_alert": int(round(float(profile["size"]) * float(profile["alert_window_rate"]))),
            "alert_rate": float(profile["alert_window_rate"]),
            "unk_share": float(profile.get("unk_token_share", float("nan"))),
            "top_templates": " || ".join(f"{int(event['count'])}x {event['template']}" for event in events),
        })
    pd.DataFrame(rows).to_csv(path, index=False)


def _save_cluster_profile_tables(profiles: list[dict], out_root: Path, report_root: Path) -> None:
    (out_root / "cluster_profiles.json").write_text(json.dumps(profiles, indent=2) + "\n", encoding="utf-8")
    pd.DataFrame([{
        "cluster": profile["cluster"],
        "cluster_name": profile.get("cluster_name", f"Cluster {profile['cluster']}"),
        "cluster_family": profile.get("cluster_family", ""),
        "size": profile["size"],
        "share": profile["share"],
        "alert_window_rate": profile["alert_window_rate"],
        "unk_token_share": profile.get("unk_token_share", float("nan")),
        "unk_window_share": profile.get("unk_window_share", float("nan")),
        "mean_ts_start": profile["mean_ts_start"],
        "top_alert_tags": " | ".join(item["tag"] for item in profile["top_alert_tags"]),
        "top_events": " | ".join(item["template"] for item in profile["top_events_by_frequency"][:3]),
    } for profile in profiles]).to_csv(report_root / "tables" / "cluster_profiles.csv", index=False)


def _plot_named_cluster_figures(profiles: list[dict], sample_data: Any, best_deep: str,
                                figures_dir: Path, test_alert_rate: float | None = None) -> None:
    names, families = load_cluster_names()
    sample_clusters = sample_data["cluster"]
    sample_alerts = sample_data["has_alert"].astype(bool)
    plot_labels = sample_data["alert_tag"].astype(str)
    sample_coords = sample_data["coordinates"]

    family_order = [
        "unk_noise",
        "routine_empty",
        "hw_correctable",
        "app_io_failure",
        "node_interrupt",
        "serious_alert",
    ]
    family_colors = {
        "unk_noise": "#9C755F",
        "routine_empty": "#72B7B2",
        "hw_correctable": "#4C78A8",
        "app_io_failure": "#F58518",
        "node_interrupt": "#B279A2",
        "serious_alert": "#E45756",
        "unassigned": "#BAB0AC",
    }

    # 1. UMAP: left colored by semantic family (named), right colored by alert status
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.4))
    point_families = np.array([
        names.get(int(cid), {}).get("cluster_family_key", "unassigned") for cid in sample_clusters
    ])
    for fam_key in family_order:
        mask = point_families == fam_key
        if not mask.any():
            continue
        fam_clusters = sorted({int(c) for c in sample_clusters[mask]})
        id_note = ", ".join(f"#{c}" for c in fam_clusters[:4]) + (", …" if len(fam_clusters) > 4 else "")
        axes[0].scatter(
            sample_coords[mask, 0], sample_coords[mask, 1],
            s=4, alpha=0.65, color=family_colors[fam_key],
            label=f"{families.get(fam_key, fam_key)} ({id_note})",
        )
    axes[0].set_title(f"UMAP jendela uji: keluarga cluster ({best_deep.upper()})")
    axes[0].legend(loc="best", fontsize=7.5, markerscale=2.5, frameon=True)

    for is_al, lbl, col in ((False, "Normal", "#4C78A8"), (True, "Alert", "#E45756")):
        m = sample_alerts == is_al
        axes[1].scatter(sample_coords[m, 0], sample_coords[m, 1], s=4, alpha=0.65, color=col, label=lbl)
    axes[1].set_title("UMAP jendela uji: normal vs alert")
    axes[1].legend(loc="best", fontsize=8.5, markerscale=2.5, frameon=True)
    for ax in axes:
        ax.set_xlabel("UMAP 1")
        ax.set_ylabel("UMAP 2")
    _savefig(fig, figures_dir / "clu_umap_clusters.png")

    # 2. Standalone UMAP alert status
    fig, ax = plt.subplots(figsize=(7.2, 5.2))
    for is_al, lbl, col in ((False, "Normal", "#4C78A8"), (True, "Alert", "#E45756")):
        m = sample_alerts == is_al
        ax.scatter(sample_coords[m, 0], sample_coords[m, 1], s=4, alpha=0.65, color=col, label=lbl)
    ax.set_title("UMAP jendela uji: status normal vs alert")
    ax.set_xlabel("UMAP 1")
    ax.set_ylabel("UMAP 2")
    ax.legend(loc="best", fontsize=9, markerscale=2.5, frameon=True)
    _savefig(fig, figures_dir / "clu_umap_alerts.png")

    if not profiles:
        return

    # 3. Alert rate per named cluster (horizontal sorted bar chart)
    by_alert = sorted(profiles, key=lambda r: (r["alert_window_rate"], r["size"]), reverse=False)
    labels_alert = [format_cluster_label(r["cluster"], names, include_id=True, max_len=44) for r in by_alert]
    rates_pct = [100.0 * r["alert_window_rate"] for r in by_alert]
    colors_alert = [family_colors.get(r.get("cluster_family_key", "unassigned"), "#E45756") for r in by_alert]

    fig, ax = plt.subplots(figsize=(11.5, 7.6))
    bars = ax.barh(labels_alert, rates_pct, color=colors_alert, alpha=0.9)
    if test_alert_rate is not None:
        ax.axvline(100.0 * test_alert_rate, color="#1F2933", linestyle="--", linewidth=1.2, zorder=2,
                   label=f"Rata-rata uji ({_fmt_idn(100.0 * test_alert_rate, 2)}%)")
        ax.legend(loc="lower right", fontsize=9)
    for bar, row in zip(bars, by_alert):
        val = 100.0 * row["alert_window_rate"]
        ax.text(val + 1.2, bar.get_y() + bar.get_height() / 2,
                f"{_fmt_idn(val, 1)}% (n={_fmt_idn(row['size'])})",
                va="center", ha="left", color="#1F2933", fontsize=8, zorder=4,
                bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "none", "pad": 0.6})
    ax.set_xlim(0, 124)
    ax.set_xlabel("Proporsi jendela ber-alert (%)")
    ax.set_ylabel("Cluster (ID & nama)")
    ax.set_title("Tingkat alert tiap cluster bernama (data uji)")
    _savefig(fig, figures_dir / "clu_cluster_alert_rate.png")

    # 4. Cluster sizes on log scale with accurate numeric placement (fixes dot-thousand parsing bug)
    by_size = sorted(profiles, key=lambda r: r["size"])
    labels_size = [format_cluster_label(r["cluster"], names, include_id=True, max_len=44) for r in by_size]
    sizes = [int(r["size"]) for r in by_size]
    colors_size = [family_colors.get(r.get("cluster_family_key", "unassigned"), "#4C78A8") for r in by_size]

    fig, ax = plt.subplots(figsize=(11.5, 7.8))
    y_pos = np.arange(len(by_size))
    ax.hlines(y=y_pos, xmin=1, xmax=sizes, color=colors_size, linewidth=2.2, alpha=0.8)
    ax.scatter(sizes, y_pos, color=colors_size, s=48, zorder=3)
    ax.set_xscale("log")
    ax.set_xlim(0.8, max(sizes) * 4.5)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels_size, fontsize=8.5)
    for y, row in zip(y_pos, by_size):
        s_val = int(row["size"])
        pct = 100.0 * float(row["share"])
        ax.text(s_val * 1.18, y, f"{_fmt_idn(s_val)} ({_fmt_idn(pct, 2)}%)", va="center", fontsize=8)
    ax.set_xlabel("Jumlah jendela uji (skala logaritmik)")
    ax.set_ylabel("Cluster (ID & nama)")
    ax.set_title(f"Ukuran {len(profiles)} cluster aktif pada data uji (skala logaritmik)")
    ax.grid(axis="x", linestyle=":", alpha=0.5)
    _savefig(fig, figures_dir / "clu_cluster_sizes.png")

    # 5. Confusion heatmap: alert tag vs named cluster
    confusion = pd.crosstab(pd.Series(plot_labels, name="Tag alert"),
                            pd.Series(sample_clusters, name="Cluster"),
                            normalize="columns")
    ordered_cols = sorted(confusion.columns, key=lambda c: int(c))
    confusion = confusion[ordered_cols]
    confusion.columns = [format_cluster_label(int(c), names, include_id=True, max_len=28) for c in ordered_cols]
    fig, ax = plt.subplots(figsize=(14.5, 8.2))
    sns.heatmap(confusion, cmap="Blues", ax=ax, cbar_kws={"label": "Proporsi per cluster"})
    ax.set_title("Komposisi tag alert per cluster bernama (sampel uji)")
    ax.set_xlabel("Cluster")
    ax.set_ylabel("Tag alert")
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", fontsize=8)
    plt.setp(ax.get_yticklabels(), fontsize=8)
    _savefig(fig, figures_dir / "clu_confusion_tag_vs_cluster.png")


def _build_cluster_catalog(best_deep: str) -> tuple[pd.DataFrame, dict[int, tuple[float, float]]]:
    """Predict the primary deep representation's cluster ids across train/val/test for every centroid."""
    names, _ = load_cluster_names()
    hand = np.load(REPO_ROOT / "handoff" / "windows.npz")
    bundle = joblib.load(REPO_ROOT / "artifacts" / "clusters" / f"kmeans_{best_deep}.joblib")
    vocab = json.loads((REPO_ROOT / "artifacts" / "vocab.json").read_text(encoding="utf-8"))["event_to_index"]
    idx2evt = {int(v): int(k) for k, v in vocab.items()}
    templates = pd.read_csv(REPO_ROOT / "data" / "processed" / "templates.csv").set_index("event_id")["template"].to_dict()

    preds, splits_x = {}, {}
    embed_root = REPO_ROOT / "artifacts" / "embeddings"
    for sp in ("train", "val", "test"):
        x = hand[f"X_{sp}"]
        splits_x[sp] = x
        emb = np.asarray(np.load(embed_root / f"{best_deep}_{sp}_oov.npy", mmap_mode="r"))
        preds[sp] = bundle["model"].predict(bundle["scaler"].transform(emb))

    test_unk_stats: dict[int, tuple[float, float]] = {}
    rows = []
    n_clusters = int(bundle["k"])
    for cid in range(n_clusters):
        tr_m = preds["train"] == cid
        va_m = preds["val"] == cid
        te_m = preds["test"] == cid
        te_sub = splits_x["test"][te_m]
        unk_tok = float((te_sub == 1).mean()) if te_m.any() else float("nan")
        unk_win = float((te_sub == 1).any(axis=1).mean()) if te_m.any() else float("nan")
        if te_m.any():
            test_unk_stats[cid] = (unk_tok, unk_win)

        ref_sub = te_sub if te_m.any() else (splits_x["train"][tr_m] if tr_m.any() else splits_x["val"][va_m])
        top_tpl = "<CENTROID KOSONG>"
        if len(ref_sub):
            valid = ref_sub[ref_sub > 1]
            if len(valid):
                ids, cnts = np.unique(valid, return_counts=True)
                best_tok = int(ids[np.argmax(cnts)])
                top_tpl = str(templates.get(idx2evt.get(best_tok, -1), "<UNK>"))
            else:
                top_tpl = "<UNK>"
        meta = names.get(cid, {})
        rows.append({
            "cluster": cid,
            "cluster_name": meta.get("cluster_name", f"Cluster {cid}"),
            "cluster_family": meta.get("cluster_family", ""),
            "status_in_test": meta.get("status_in_test", "active" if te_m.any() else "inactive_in_test"),
            "train_size": int(tr_m.sum()),
            "val_size": int(va_m.sum()),
            "test_size": int(te_m.sum()),
            "unk_token_share_test": unk_tok,
            "unk_window_share_test": unk_win,
            "dominant_non_unk_template": top_tpl,
        })
    return pd.DataFrame(rows), test_unk_stats


def refresh_named_outputs(config_path: str = "configs/default.yaml", figures_only: bool = False) -> dict:
    """Enrich existing S06 cluster profiles, tables, and figures with Indonesian cluster names."""
    out_root = REPO_ROOT / "artifacts" / "clusters"
    report_root = REPO_ROOT / "reports"
    profiles_path = out_root / "cluster_profiles.json"
    profiles = json.loads(profiles_path.read_text(encoding="utf-8"))

    results_path = report_root / "results.json"
    res = json.loads(results_path.read_text(encoding="utf-8")) if results_path.is_file() else {}
    best_deep = res.get("clustering_summary", {}).get("best_deep_representation", "lstm")
    test_alert_rate = res.get("preprocessing", {}).get("per_split", {}).get("test", {}).get("alert_window_ratio")
    n_all_centroids = len(load_cluster_names()[0])

    if not figures_only:
        catalog_df, test_unk_stats = _build_cluster_catalog(best_deep)
        catalog_df.to_csv(report_root / "tables" / "cluster_names_all.csv", index=False)
        n_all_centroids = len(catalog_df)

        for p in profiles:
            cid = int(p["cluster"])
            if cid in test_unk_stats:
                p["unk_token_share"], p["unk_window_share"] = test_unk_stats[cid]
        profiles = enrich_cluster_profiles(profiles)
        _save_cluster_profile_tables(profiles, out_root, report_root)

        mixing_path = report_root / "tables" / "cluster_mixing.csv"
        if mixing_path.is_file():
            names, _ = load_cluster_names()
            mixing_df = pd.read_csv(mixing_path)
            mixing_df["cluster_name"] = [names.get(int(c), {}).get("cluster_name", f"Cluster {int(c)}")
                                         for c in mixing_df["cluster"]]
            mixing_df["cluster_family"] = [names.get(int(c), {}).get("cluster_family", "")
                                           for c in mixing_df["cluster"]]
            cols = ["cluster", "cluster_name", "cluster_family"] + [
                c for c in mixing_df.columns if c not in ("cluster", "cluster_name", "cluster_family")
            ]
            mixing_df[cols].to_csv(mixing_path, index=False)
    else:
        profiles = enrich_cluster_profiles(profiles)

    sample_data = np.load(out_root / "umap_sample.npz")
    _plot_named_cluster_figures(profiles, sample_data, best_deep, report_root / "figures", test_alert_rate)
    return {"n_named_test_clusters": len(profiles), "n_all_centroids": n_all_centroids}


def run(config_path: str = "configs/default.yaml", sample: bool = False) -> dict:
    cfg = load_config(config_path)
    seed = int(cfg["seed"])
    data_root = REPO_ROOT / "data" / "processed"
    metadata = pd.read_parquet(data_root / "windows_meta.parquet")
    windows_all = np.load(data_root / "windows_X.npy", mmap_mode="r")
    oov_path = data_root / "windows_X_oov.npy"
    if not oov_path.is_file():
        raise FileNotFoundError(f"{oov_path} is missing; run scripts/s02_preprocess.py first")
    windows_oov_all = np.load(oov_path, mmap_mode="r")
    if len(windows_oov_all) != len(metadata):
        raise ValueError("windows_X_oov.npy and windows_meta.parquet do not align")
    split_codes = metadata["split"].to_numpy()
    split_oov = {name: np.asarray(windows_oov_all[split_codes == name]) for name in ("train", "val", "test")}
    train_data = np.load(REPO_ROOT / "handoff" / "windows.npz")
    splits = {name: train_data[f"X_{name}"] for name in ("train", "val", "test")}
    split_meta = {name: metadata.loc[metadata["split"] == name].reset_index(drop=True)
                  for name in ("train", "val", "test")}

    if sample:
        limits = {"train": 5000, "val": 2000, "test": 2000}
        splits = {name: values[:limits[name]] for name, values in splits.items()}
        split_oov = {name: values[:limits[name]] for name, values in split_oov.items()}
        split_meta = {name: frame.iloc[:limits[name]].copy() for name, frame in split_meta.items()}
        windows_all = np.concatenate(list(splits.values()), axis=0)
        windows_oov_all = np.concatenate(list(split_oov.values()), axis=0)
        out_root = REPO_ROOT / "artifacts" / "sample" / "clusters"
        report_root = REPO_ROOT / "reports" / "sample"
    else:
        out_root = REPO_ROOT / "artifacts" / "clusters"
        report_root = REPO_ROOT / "reports"
    out_root.mkdir(parents=True, exist_ok=True)
    (report_root / "tables").mkdir(parents=True, exist_ok=True)
    (report_root / "figures").mkdir(parents=True, exist_ok=True)

    if any(len(splits[name]) != len(split_meta[name]) for name in splits):
        raise ValueError("handoff windows and windows_meta split rows do not align")
    if not sample and len(windows_all) != len(metadata):
        raise ValueError("windows_X.npy and windows_meta.parquet do not align")
    if not sample and len(splits["train"]) + len(splits["val"]) + len(splits["test"]) != len(metadata) - int((metadata["split"] == "gap").sum()):
        raise ValueError("handoff split sizes do not match windows_meta.parquet")

    labels = {
        "has_alert": {name: frame["has_alert"].to_numpy(dtype=bool) for name, frame in split_meta.items()},
        "alert_tag": {name: frame["alert_tag"].astype(str).to_numpy() for name, frame in split_meta.items()},
    }
    vocab_data = json.loads((REPO_ROOT / "artifacts" / "vocab.json").read_text(encoding="utf-8"))
    vocab = {int(event): int(index) for event, index in vocab_data["event_to_index"].items()}
    vocab_size = int(train_data["vocab_size"])
    del train_data
    templates = pd.read_csv(data_root / "templates.csv")
    representations = ("bow", "tfidf_svd", "lstm", "gru")
    k_values = list(cfg["clustering"]["k_values"])
    if sample:
        k_values = [k for k in k_values if k <= 16]
    sweep_rows, metrics_rows, chosen, best_validation, best_features, test_clusters = [], [], {}, {}, {}, {}
    for name in representations:
        feature_splits, transform = _load_features(name, splits, vocab_size, cfg, sample)
        model, best_k, sweep = choose_k(
            feature_splits["train"], feature_splits["val"], k_values,
            int(cfg["clustering"]["silhouette_sample"]), seed,
        )
        for row in sweep:
            sweep_rows.append({"representation": name, **row})
        val_prediction = model.predict(feature_splits["val"])
        val_external = external_metrics(val_prediction, labels["has_alert"]["val"], labels["alert_tag"]["val"])
        best_validation[name] = {
            "silhouette": next(row["silhouette_val"] for row in sweep if row["k"] == best_k),
            "nmi_alert_tag": val_external["nmi_alert_tag"],
        }

        seed_results = []
        test_prediction = None
        chosen_model = None
        for model_seed in cfg["clustering"]["seeds"]:
            repeat = model if int(model_seed) == seed else fit_kmeans(feature_splits["train"], best_k, int(model_seed))
            prediction = repeat.predict(feature_splits["test"])
            seed_metrics = external_metrics(prediction, labels["has_alert"]["test"], labels["alert_tag"]["test"])
            seed_results.append(seed_metrics)
            if int(model_seed) == seed:
                chosen_model, test_prediction = repeat, prediction

        test_scores = {
            **internal_metrics(feature_splits["test"], test_prediction,
                               int(cfg["clustering"]["silhouette_sample"]), seed),
            **seed_results[0],
        }
        test_scores["nmi_alert_mean"] = float(np.mean([row["nmi_alert"] for row in seed_results]))
        test_scores["nmi_alert_std"] = float(np.std([row["nmi_alert"] for row in seed_results]))
        test_scores["ari_alert_mean"] = float(np.mean([row["ari_alert"] for row in seed_results]))
        test_scores["ari_alert_std"] = float(np.std([row["ari_alert"] for row in seed_results]))
        test_scores["alert_window_rate"] = float(np.mean(labels["has_alert"]["test"]))
        test_scores.update({"representation": name, "algorithm": "MiniBatchKMeans", "k": best_k,
                            "split": "test", "seeds_checked": len(seed_results)})
        metrics_rows.append(test_scores)
        test_clusters[name] = test_prediction
        chosen[name] = {"model": chosen_model, "k": best_k, **transform}
        joblib.dump(chosen[name], out_root / f"kmeans_{name}.joblib", compress=3)
        if name in ("lstm", "gru"):
            best_features[name] = feature_splits
        del feature_splits

    best_deep = choose_best_deep(best_validation)
    best_model = chosen[best_deep]["model"]
    best_prediction = best_model.predict(best_features[best_deep]["test"])
    hdbscan_metrics, _, coordinates, plot_indices = _hdbscan(
        best_features[best_deep], labels, cfg, seed, out_root / "umap_sample.npz", best_prediction,
    )
    hdbscan_metrics["representation"] = best_deep
    metrics_rows.append(hdbscan_metrics)

    test_profiles = []
    if not sample:
        # Profile the test windows, which have not influenced model selection or fitting.
        test_profiles = _profile_clusters(
            best_features[best_deep]["test"], best_prediction, split_oov["test"], windows_oov_all,
            split_meta["test"], vocab, templates, raw_windows=splits["test"],
        )
        _save_cluster_profile_tables(test_profiles, out_root, report_root)
        _save_mixing_table(test_profiles, report_root / "tables" / "cluster_mixing.csv")

    sweep = pd.DataFrame(sweep_rows)
    metrics = pd.DataFrame(metrics_rows)
    sweep.to_csv(report_root / "tables" / "clustering_k_sweep.csv", index=False)
    metrics.to_csv(report_root / "tables" / "clustering_metrics.csv", index=False)
    _plot_sweep(sweep, report_root / "figures" / "clu_k_sweep.png")

    sample_data = np.load(out_root / "umap_sample.npz")
    _plot_named_cluster_figures(
        test_profiles, sample_data, best_deep, report_root / "figures",
        test_alert_rate=float(np.mean(labels["has_alert"]["test"])),
    )

    fig, ax = plt.subplots(figsize=(8, 4.5))
    validation_frame = pd.DataFrame([
        {"representation": name, **values} for name, values in best_validation.items()
    ])
    sns.barplot(data=validation_frame, x="representation", y="silhouette", ax=ax, color="#4C78A8")
    ax.set_title("Perbandingan silhouette pada validation")
    ax.set_xlabel("Representasi")
    ax.set_ylabel("Silhouette")
    _savefig(fig, report_root / "figures" / "clu_representation_comparison.png")

    oov_info = json.loads((REPO_ROOT / "artifacts" / "oov_backoff.json").read_text(encoding="utf-8"))
    results = {
        "metrics": metrics_rows,
        "best_deep_representation": best_deep,
        "validation": best_validation,
        "deep_features": "oov_backoff",
        "oov_backoff": {"n_unknown_events": oov_info["n_unknown_events"], "n_mapped": oov_info["n_mapped"],
                        "min_similarity": oov_info["min_similarity"]},
    }
    if not sample:
        results_path = REPO_ROOT / "reports" / "results.json"
        report_results = json.loads(results_path.read_text(encoding="utf-8"))
        report_results["clustering"] = metrics_rows
        shuffled = {}
        for representation in ("bow", "tfidf_svd", "lstm", "gru"):
            clusters = test_clusters[representation]
            rng = np.random.default_rng(seed)
            shuffled[representation] = {
                "has_alert": float(normalized_mutual_info_score(
                    rng.permutation(labels["has_alert"]["test"]), clusters)),
                "alert_tag": float(normalized_mutual_info_score(
                    rng.permutation(labels["alert_tag"]["test"]), clusters)),
            }
        report_results.setdefault("sanity", {})["shuffled_label_nmi"] = shuffled
        report_results["clustering_summary"] = results
        results_path.write_text(json.dumps(report_results, indent=2) + "\n", encoding="utf-8")
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/default.yaml")
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--refresh-names", action="store_true",
                        help="enrich existing S06 profiles and redraw named cluster figures")
    parser.add_argument("--figures", action="store_true",
                        help="only redraw named cluster figures from saved profiles")
    args = parser.parse_args()
    if args.refresh_names or args.figures:
        result = refresh_named_outputs(args.config, figures_only=args.figures)
    else:
        result = run(args.config, args.sample)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
