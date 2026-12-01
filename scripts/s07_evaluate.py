"""S07: consolidate results, anomaly-score view, error analysis, window-size sensitivity."""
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
import torch
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.preprocessing import StandardScaler

from bgllog.clustering import event_count_matrix, external_metrics, fit_kmeans, internal_metrics
from bgllog.embed import embed_windows
from bgllog.evaluation import anomaly_scores, check_results_schema, tag_separation
from bgllog.io import REPO_ROOT, get_logger, load_config, set_seed
from bgllog.models import build_model
from bgllog.windows import UNK, apply_vocab, build_windows, chronological_split
from s05_extract_embeddings import mean_window_loss

SPLITS = ("train", "val", "test")
MODELS = ("lstm", "gru")


def _load_model(name: str) -> torch.nn.Module:
    root = REPO_ROOT / "artifacts" / "models" / name
    cfg = json.loads((root / "config.json").read_text(encoding="utf-8"))["model"]
    model = build_model(cfg, int(cfg["vocab_size"]), name)
    model.load_state_dict(torch.load(root / "best.pt", map_location="cpu", weights_only=False)["model"])
    return model.eval()


def _load_data(sample_limit: int | None) -> tuple[dict, dict]:
    hand = np.load(REPO_ROOT / "handoff" / "windows.npz")
    meta = pd.read_parquet(REPO_ROOT / "data" / "processed" / "windows_meta.parquet")
    windows, frames = {}, {}
    for split in SPLITS:
        windows[split] = hand[f"X_{split}"][:sample_limit]
        frames[split] = meta.loc[meta["split"] == split].reset_index(drop=True).iloc[:sample_limit]
        if len(windows[split]) != len(frames[split]):
            raise ValueError(f"{split}: windows and metadata do not align")
    return windows, frames


def _window_losses(windows: dict, cache: Path, batch_size: int, force: bool) -> dict:
    """Per-window mean next-event loss for both models on val and test (cached)."""
    if cache.is_file() and not force:
        stored = np.load(cache)
        return {key: stored[key] for key in stored.files}
    losses = {}
    for name in MODELS:
        model = _load_model(name)
        for split in ("val", "test"):
            losses[f"{name}_{split}"] = mean_window_loss(model, windows[split], batch_size)
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(cache, **losses)
    return losses


def _anomaly_table(losses: dict, windows: dict, frames: dict) -> pd.DataFrame:
    rows = []
    for split in ("val", "test"):
        unk_share = (windows[split] == UNK).mean(axis=1)
        subsets = {"all": np.ones(len(unk_share), dtype=bool), "unk_free": unk_share == 0}
        scores = {**{name: losses[f"{name}_{split}"] for name in MODELS}, "unk_share_only": unk_share}
        for subset, mask in subsets.items():
            alert = frames[split]["has_alert"].to_numpy(dtype=bool)[mask]
            for scorer, values in scores.items():
                if scorer == "unk_share_only" and subset == "unk_free":
                    continue  # constant zero by definition
                if len(np.unique(alert)) < 2:
                    continue
                rows.append({"scorer": scorer, "split": split, "subset": subset,
                             **anomaly_scores(values[mask], alert)})
    return pd.DataFrame(rows)


def _error_analysis(windows: dict, frames: dict, cfg: dict) -> dict[str, pd.DataFrame]:
    """Cluster the test split with the saved S06 LSTM model and describe where it works and fails."""
    bundle = joblib.load(REPO_ROOT / "artifacts" / "clusters" / "kmeans_lstm.joblib")
    root = REPO_ROOT / "artifacts" / "embeddings"
    scaled, predicted = {}, {}
    for split in ("val", "test"):
        embedding = np.load(root / f"lstm_{split}.npy")[:len(windows[split])]
        scaled[split] = bundle["scaler"].transform(embedding.astype(np.float32))
        predicted[split] = bundle["model"].predict(scaled[split])

    clusters = predicted["test"]
    frame = frames["test"]
    alert = frame["has_alert"].to_numpy(dtype=bool)
    tags = frame["alert_tag"].astype(str).to_numpy()
    vocab = json.loads((REPO_ROOT / "artifacts" / "vocab.json").read_text(encoding="utf-8"))["event_to_index"]
    templates = pd.read_csv(REPO_ROOT / "data" / "processed" / "templates.csv").set_index("event_id")["template"]
    text = {int(index): str(templates.loc[int(event)]) for event, index in vocab.items()}
    text[UNK] = "<UNK>"

    def describe(tokens: np.ndarray, top: int = 3) -> str:
        ids, counts = np.unique(tokens[tokens > 0], return_counts=True)
        order = np.argsort(-counts)[:top]
        return " || ".join(f"{int(counts[i])}x {text.get(int(ids[i]), '?')}" for i in order)

    per_cluster = pd.DataFrame({"cluster": clusters, "alert": alert}).groupby("cluster")["alert"].agg(["size", "sum", "mean"])
    mixed = per_cluster[per_cluster["size"] >= cfg["evaluation"]["mixed_min_cluster_size"]].copy()
    mixed["mixing"] = np.minimum(mixed["mean"], 1 - mixed["mean"])
    mixed = mixed.sort_values(["mixing", "size"], ascending=False).head(5).reset_index()
    mixed = mixed.rename(columns={"size": "n_windows", "sum": "n_alert", "mean": "alert_rate"})
    mixed["unk_share"] = [float((windows["test"][clusters == c] == UNK).mean()) for c in mixed["cluster"]]
    mixed["top_templates"] = [describe(windows["test"][clusters == c].reshape(-1)) for c in mixed["cluster"]]

    rate = per_cluster["mean"].reindex(clusters).to_numpy()
    base = alert.mean()
    separation = tag_separation(clusters, tags)
    examples = []

    def add(kind: str, index: int, reason: str) -> None:
        cluster = int(clusters[index])
        examples.append({
            "verdict": kind, "window_id": int(frame["window_id"].iloc[index]), "cluster": cluster,
            "has_alert": bool(alert[index]), "alert_tag": tags[index],
            "cluster_alert_rate": float(per_cluster.loc[cluster, "mean"]),
            "cluster_size": int(per_cluster.loc[cluster, "size"]), "why": reason,
            "window_templates": describe(windows["test"][index]),
        })

    # Right: one alert window per well-separated tag (cluster majority is that tag), then normal windows
    # from the largest clusters without any alert until there are three examples.
    for row in separation[(separation["precision"] > 0.5) & (separation["n_windows"] >= 20)].itertuples():
        if len(examples) < 3:
            hit = np.flatnonzero((tags == row.alert_tag) & (clusters == row.best_cluster))[0]
            add("right", int(hit), f"{row.alert_tag} window in the cluster that is mostly this tag")
    clean = per_cluster[per_cluster["sum"] == 0].sort_values("size", ascending=False)
    for cluster in clean.index[: 3 - len(examples)]:
        add("right", int(np.flatnonzero(clusters == cluster)[0]), "normal window in a cluster with no alert at all")
    # Wrong: alert windows hidden (a) in a below-base-rate cluster and (b) in the biggest cluster.
    biggest = per_cluster["size"].idxmax()
    for mask, reason in ((alert & (rate < base), "alert window placed in a mostly-normal cluster"),
                         (alert & (clusters == biggest), "alert window absorbed by the biggest mixed cluster")):
        found = np.flatnonzero(mask)
        if len(found):
            top = pd.Series(tags[found]).value_counts().index[0]
            add("wrong", int(found[tags[found] == top][0]), reason)

    val_vs_test = pd.DataFrame([{
        "split": split,
        "alert_window_rate": float(frames[split]["has_alert"].mean()),
        "unk_token_share": float((windows[split] == UNK).mean()),
        "first_ts": int(frames[split]["ts_start"].min()),
        "last_ts": int(frames[split]["ts_end"].max()),
        **internal_metrics(scaled[split], predicted[split], cfg["clustering"]["silhouette_sample"], cfg["seed"]),
        **external_metrics(predicted[split], frames[split]["has_alert"].to_numpy(dtype=bool),
                           frames[split]["alert_tag"].astype(str).to_numpy()),
    } for split in ("val", "test")])

    mostly_alert = rate > 0.5
    coverage = pd.DataFrame([{
        "alert_windows": int(alert.sum()),
        "alert_windows_in_mostly_alert_clusters": int((alert & mostly_alert).sum()),
        "normal_windows_in_mostly_alert_clusters": int((~alert & mostly_alert).sum()),
        "alert_windows_in_below_base_rate_clusters": int((alert & (rate < base)).sum()),
        "n_clusters_used": int(len(per_cluster)),
        "n_mostly_alert_clusters": int((per_cluster["mean"] > 0.5).sum()),
    }])
    return {"eval_tag_separation": separation, "eval_mixed_clusters": mixed,
            "eval_error_examples": pd.DataFrame(examples), "eval_val_vs_test": val_vs_test,
            "eval_alert_coverage": coverage}


def _sensitivity(cfg: dict, sample: bool) -> pd.DataFrame:
    """Re-run K-Means with other window sizes on a subsample, keeping the S06 k and the S02 vocabulary."""
    seed = int(cfg["seed"])
    parsed = REPO_ROOT / "data" / "interim" / "parsed.parquet"
    lines = pd.read_parquet(parsed, columns=["event_id", "label", "is_alert"])
    codes, _ = pd.factorize(lines["label"].astype(str).where(lines["is_alert"]), sort=True)
    vocab = {int(e): int(i) for e, i in json.loads(
        (REPO_ROOT / "artifacts" / "vocab.json").read_text(encoding="utf-8"))["event_to_index"].items()}
    events = apply_vocab(lines["event_id"].to_numpy(), vocab)
    is_alert = lines["is_alert"].to_numpy(dtype=bool)
    del lines
    vocab_size = max(vocab.values()) + 1
    model = _load_model("lstm")
    limits = cfg["evaluation"]["sensitivity_subsample"]
    if sample:
        limits = {name: 2000 for name in SPLITS}
    chosen_k = {name: int(joblib.load(REPO_ROOT / "artifacts" / "clusters" / f"kmeans_{name}.joblib")["k"])
                for name in cfg["evaluation"]["sensitivity_representations"]}
    rows = []
    for size in cfg["evaluation"]["window_sizes"]:
        built = build_windows(events, is_alert, codes, int(size), int(size) // 2)
        split = chronological_split(len(built["X"]), cfg["windows"]["split"], cfg["windows"]["gap_windows"])
        rng = np.random.default_rng(seed)
        picks = {}
        for name in SPLITS:
            pool = np.flatnonzero(split == name)
            picks[name] = np.sort(rng.choice(pool, min(len(pool), limits[name]), replace=False))
        x = {name: built["X"][index] for name, index in picks.items()}
        for representation in cfg["evaluation"]["sensitivity_representations"]:
            if representation == "lstm":
                emb = {n: embed_windows(model, x[n], pooling=cfg["embed"]["pooling"],
                                        batch_size=cfg["embed"]["batch_size"]) for n in SPLITS}
                scaler = StandardScaler().fit(emb["train"])
                features = {n: scaler.transform(emb[n]) for n in SPLITS}
            else:
                features = {n: event_count_matrix(x[n], vocab_size) for n in SPLITS}
                if representation == "tfidf_svd":
                    tfidf = TfidfTransformer().fit(features["train"])
                    dims = min(cfg["clustering"]["svd_dims"], vocab_size - 1)
                    svd = TruncatedSVD(dims, n_iter=7, random_state=seed).fit(tfidf.transform(features["train"]))
                    features = {n: svd.transform(tfidf.transform(features[n])) for n in SPLITS}
            for model_seed in cfg["clustering"]["seeds"]:
                kmeans = fit_kmeans(features["train"], chosen_k[representation], int(model_seed))
                for name in ("val", "test"):
                    index = picks[name]
                    has_alert = built["has_alert"][index]
                    scores = external_metrics(kmeans.predict(features[name]), has_alert,
                                              built["alert_tag_code"][index])
                    rows.append({"window_size": int(size), "representation": representation,
                                 "k": chosen_k[representation], "split": name, "seed": int(model_seed),
                                 "n_train": len(picks["train"]), "n_eval": len(index),
                                 "alert_window_rate": float(has_alert.mean()),
                                 "nmi_alert": scores["nmi_alert"], "nmi_alert_tag": scores["nmi_alert_tag"]})
    keys = ["window_size", "representation", "k", "split", "n_train", "n_eval", "alert_window_rate"]
    return pd.DataFrame(rows).groupby(keys, as_index=False, sort=False).agg(
        nmi_alert_mean=("nmi_alert", "mean"), nmi_alert_std=("nmi_alert", "std"),
        nmi_alert_tag_mean=("nmi_alert_tag", "mean"), nmi_alert_tag_std=("nmi_alert_tag", "std"))


def _final_summary(results: dict) -> pd.DataFrame:
    rows: list[dict] = []

    def add(section: str, item: str, metric: str, value, split: str = "-") -> None:
        rows.append({"section": section, "item": item, "metric": metric, "split": split, "value": value})

    for key in ("n_lines", "n_alert_lines", "alert_line_ratio", "n_templates", "n_windows", "n_windows_with_alert"):
        add("dataset", "BGL", key, results["dataset"][key])
    for name in MODELS:
        for split in ("val", "test", "test_unk_free"):
            for metric in ("loss", "perplexity", "top1", "top5", "top1_on_changes"):
                add("dl", name, metric, results["dl"][name][split][metric], split)
    detail = results["dl"]["baselines"]["detail"]
    for split in ("val_all", "test_all", "test_unk_free"):
        for name in ("most_frequent", "bigram", "repeat_last"):
            for metric in ("top1", "top1_on_changes"):
                add("dl_baseline", name, metric, detail[split][name][metric], split)
    for row in results["clustering"]:
        item = f"{row['representation']}/{row['algorithm']} k={row['k']}"
        for metric in ("silhouette", "davies_bouldin", "nmi_alert", "nmi_alert_tag", "ari_alert_tag", "purity_alert"):
            add("clustering", item, metric, row[metric], row["split"])
        add("clustering", item, "nmi_alert_std_over_seeds", row["nmi_alert_std"], row["split"])
    for row in results["evaluation"]["anomaly_score"]:
        for metric in ("auroc", "average_precision", "base_rate"):
            add("anomaly_score", row["scorer"], metric, row[metric], f"{row['split']}_{row['subset']}")
    patterns = results["patterns"]
    for key in ("n_prealert_windows", "n_control_windows", "n_itemsets", "n_rules", "n_sequential_patterns"):
        add("patterns", "mining", key, patterns[key])
    for key, value in patterns["checks"]["temporal_holdout"].items():
        add("patterns", "temporal_holdout", key, value)
    for key, value in patterns["checks"]["stability_seed43"].items():
        add("patterns", "stability_seed43", key, value)
    return pd.DataFrame(rows)


def _figures(tables: Path, figures: Path, losses: dict, frames: dict, results: dict, cfg: dict) -> None:
    figures.mkdir(parents=True, exist_ok=True)
    detail = results["dl"]["baselines"]["detail"]
    names = ["lstm", "gru", "bigram", "repeat_last"]
    labels = ["LSTM", "GRU", "Bigram", "Ulang event terakhir"]

    def dl_value(name: str, split: str, metric: str) -> float:
        if name in MODELS:
            return results["dl"][name]["test" if split == "test_all" else split][metric]
        return detail[split][name][metric]

    def dl_panel(ax, metric: str, title: str) -> None:
        x = np.arange(len(names))
        for offset, split, label in ((-0.2, "test_all", "Semua jendela test"),
                                     (0.2, "test_unk_free", "Test tanpa UNK")):
            bars = ax.bar(x + offset, [dl_value(n, split, metric) for n in names], 0.4, label=label)
            ax.bar_label(bars, fmt="%.3f", fontsize=7)
        ax.set_xticks(x, labels, rotation=15)
        ax.set_title(title)
        ax.set_ylabel("Akurasi")
        ax.set_ylim(0, 1.12)
        ax.legend(fontsize=8, loc="upper center", ncols=2)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    dl_panel(axes[0], "top1", "Akurasi top-1 event berikutnya")
    dl_panel(axes[1], "top1_on_changes", "Top-1 hanya saat event berubah")
    fig.tight_layout()
    fig.savefig(figures / "eval_dl_vs_baselines.png", dpi=200)
    plt.close(fig)

    alert = frames["test"]["has_alert"].to_numpy(dtype=bool)
    unk_free = frames["_unk_free_test"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for ax, mask, title in ((axes[0], np.ones(len(alert), dtype=bool), "Semua jendela test"),
                            (axes[1], unk_free, "Jendela test tanpa UNK")):
        score = losses["lstm_test"]
        upper = float(np.quantile(score[mask], cfg["evaluation"]["loss_plot_clip_quantile"]))
        bins = np.linspace(0, upper, 60)
        for flag, label, color in ((False, "Tanpa alert", "#4C78A8"), (True, "Ada alert", "#E45756")):
            ax.hist(np.clip(score[mask & (alert == flag)], 0, upper), bins=bins, density=True,
                    alpha=0.6, label=label, color=color)
        ax.set_yscale("log")
        ax.set_title(f"Loss LSTM per jendela: {title}")
        ax.set_xlabel("Rata-rata loss prediksi event berikutnya")
        ax.set_ylabel("Kepadatan (skala log)")
        ax.legend()
    fig.tight_layout()
    fig.savefig(figures / "eval_loss_alert_vs_normal.png", dpi=200)
    plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    dl_panel(axes[0, 0], "top1", "Model sekuens vs baseline (top-1)")
    clustering = pd.DataFrame(results["clustering"])
    ax = axes[0, 1]
    ticks = [f"{r.representation}\n{'KMeans' if 'KMeans' in r.algorithm else r.algorithm}" for r in clustering.itertuples()]
    bars = ax.bar(ticks, clustering["nmi_alert_tag"], color="#4C78A8")
    ax.bar_label(bars, fmt="%.3f", fontsize=8)
    ax.set_title("Clustering di test: NMI terhadap tag alert (maks. 1)")
    ax.set_ylabel("NMI")
    ax = axes[1, 0]
    anomaly = pd.DataFrame(results["evaluation"]["anomaly_score"])
    pivot = anomaly[anomaly["split"] == "test"].pivot(index="scorer", columns="subset", values="auroc")
    pivot = pivot.rename(columns={"all": "Semua", "unk_free": "Tanpa UNK"})
    pivot.rename(index={"unk_share_only": "porsi UNK saja"}).plot.bar(ax=ax, rot=0)
    ax.axhline(0.5, color="black", linestyle="--", linewidth=1)
    ax.set_title("Skor anomali di test: AUROC (0,5 = tebakan acak)")
    ax.set_xlabel("")
    ax.set_ylabel("AUROC")
    ax.set_ylim(0, 1)
    ax.legend(title="Jendela", fontsize=8)
    ax = axes[1, 1]
    holdout = results["patterns"]["checks"]["temporal_holdout"]
    matched = results["patterns"]["checks"]["time_matched_control"]
    bars = ax.bar(["Penuh\n(aturan teratas)", "Kontrol cocok waktu\n(median top-20)", "Periode akhir\n(median top-20)"],
                  [results["patterns"]["top_rules"][0]["lift"], matched["top20_median_lift"],
                   holdout["top20_median_lift_late"]], color="#72B7B2")
    ax.bar_label(bars, fmt="%.2f", fontsize=8)
    ax.axhline(1.0, color="black", linestyle="--", linewidth=1)
    ax.set_title("Pola pra-alert: lift (maks. 2; 1 = tidak informatif)")
    ax.set_ylabel("Lift")
    ax.set_ylim(0, 2.3)
    fig.tight_layout()
    fig.savefig(figures / "eval_overview.png", dpi=200)
    plt.close(fig)


def run(config_path: str, sample: bool, force: bool, figures_only: bool) -> None:
    cfg = load_config(config_path)
    set_seed(cfg["seed"])
    log = get_logger("s07", cfg)
    report_root = REPO_ROOT / "reports" / ("sample" if sample else "")
    tables, figures = report_root / "tables", report_root / "figures"
    tables.mkdir(parents=True, exist_ok=True)
    results_path = REPO_ROOT / "reports" / "results.json"
    results = json.loads(results_path.read_text(encoding="utf-8"))

    windows, frames = _load_data(2000 if sample else None)
    cache = REPO_ROOT / "artifacts" / "embeddings" / ("s07_window_loss_sample.npz" if sample else "s07_window_loss.npz")
    losses = _window_losses(windows, cache, cfg["evaluation"]["loss_batch_size"], force)
    frames["_unk_free_test"] = ~(windows["test"] == UNK).any(axis=1)

    if not figures_only:
        log.info("anomaly score")
        anomaly = _anomaly_table(losses, windows, frames)
        anomaly.to_csv(tables / "eval_anomaly_score.csv", index=False)
        log.info("error analysis")
        analysis = _error_analysis(windows, frames, cfg)
        for name, table in analysis.items():
            table.to_csv(tables / f"{name}.csv", index=False)
        sensitivity_path = tables / "eval_window_size_sensitivity.csv"
        if force or not sensitivity_path.is_file():
            log.info("window-size sensitivity")
            _sensitivity(cfg, sample).to_csv(sensitivity_path, index=False)

        # Contract aliases (never rename existing keys, only add).
        results["dirty_data"]["non_utf8_lines"] = results["dirty_data"]["lines_with_replacement_char"]
        results["dirty_data"]["timestamp_out_of_order"] = results["dirty_data"]["timestamps_out_of_order"]
        test_rate = float(frames["test"]["has_alert"].mean())
        results["sanity"]["chance_baselines"] = {
            "anomaly_auroc": 0.5, "test_average_precision": test_rate,
            "test_purity_all_one_cluster": max(test_rate, 1 - test_rate),
        }
        results["sanity"]["seeds_checked"] = list(cfg["clustering"]["seeds"])
        results["evaluation"] = {
            "selected_model": min(MODELS, key=lambda n: results["dl"][n]["val"]["loss"]),
            "selection_rule": "lowest validation loss",
            "anomaly_score": anomaly.to_dict("records"),
            "alert_coverage": analysis["eval_alert_coverage"].to_dict("records")[0],
            "val_vs_test": analysis["eval_val_vs_test"].to_dict("records"),
            "window_size_sensitivity": pd.read_csv(sensitivity_path).to_dict("records"),
        }
        problems = check_results_schema(results)
        if problems:
            raise SystemExit("results.json fails the schema check:\n" + "\n".join(problems))
        if sample:
            (report_root / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        else:
            results_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        _final_summary(results).to_csv(tables / "final_summary.csv", index=False)
    _figures(tables, figures, losses, frames, results, cfg)
    log.info("done")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/default.yaml")
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--figures", action="store_true", help="only redraw figures from saved results")
    args = parser.parse_args()
    run(args.config, args.sample, args.force, args.figures)
    return 0


if __name__ == "__main__":
    sys.exit(main())
