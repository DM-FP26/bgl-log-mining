"""S07: consolidated evaluation, named-cluster analysis, error examples, and honest gap checks."""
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
import torch.nn.functional as F

from bgllog.clustering import format_cluster_label, load_cluster_names
from bgllog.evaluation import (alert_coverage_summary, anomaly_scores, build_final_summary,
                               check_results_schema, family_summary, tag_separation)
from bgllog.io import REPO_ROOT, get_logger, load_config, set_seed
from bgllog.models import build_model
from bgllog.windows import UNK

MODELS = ("lstm", "gru")


def _fmt_idn(value: float, digits: int = 0) -> str:
    return f"{value:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _load_model(name: str) -> torch.nn.Module:
    root = REPO_ROOT / "artifacts" / "models" / name
    cfg = json.loads((root / "config.json").read_text(encoding="utf-8"))["model"]
    model = build_model(cfg, int(cfg["vocab_size"]), name)
    ckpt = torch.load(root / "best.pt", map_location="cpu", weights_only=False)
    model.load_state_dict(ckpt["model"])
    return model.eval()


def _mean_window_loss(model: torch.nn.Module, windows: np.ndarray, batch_size: int) -> np.ndarray:
    losses = []
    with torch.no_grad():
        for start in range(0, len(windows), batch_size):
            batch = torch.from_numpy(windows[start:start + batch_size].astype(np.int64))
            logits = model(batch[:, :-1])
            targets = batch[:, 1:]
            token_loss = F.cross_entropy(logits.transpose(1, 2), targets, reduction="none", ignore_index=0)
            mask = targets != 0
            per_window = (token_loss * mask).sum(1) / mask.sum(1).clamp(min=1)
            losses.append(per_window.cpu().numpy().astype(np.float32))
    return np.concatenate(losses) if losses else np.zeros(0, dtype=np.float32)


def _compute_loss_distributions(windows: dict[str, np.ndarray], batch_size: int) -> tuple[dict[str, np.ndarray], pd.DataFrame]:
    """Compute per-window next-event loss statistics on val/test without requiring alert labels."""
    losses: dict[str, np.ndarray] = {}
    rows = []
    for model_name in MODELS:
        model = _load_model(model_name)
        for split in ("val", "test"):
            x = windows[split]
            vals = _mean_window_loss(model, x, batch_size)
            losses[f"{model_name}_{split}"] = vals
            unk_share = (x == UNK).mean(axis=1)
            unk_free = unk_share == 0
            for subset_name, mask in (("all", np.ones(len(x), dtype=bool)), ("unk_free", unk_free)):
                sub = vals[mask]
                if len(sub) == 0:
                    continue
                corr = float(np.corrcoef(vals, unk_share)[0, 1]) if subset_name == "all" and np.std(unk_share) > 0 else 0.0
                rows.append({
                    "model": model_name,
                    "split": split,
                    "subset": subset_name,
                    "n_windows": int(mask.sum()),
                    "mean_loss": float(np.mean(sub)),
                    "median_loss": float(np.median(sub)),
                    "p90_loss": float(np.percentile(sub, 90)),
                    "p99_loss": float(np.percentile(sub, 99)),
                    "corr_with_unk_share": corr,
                })
    return losses, pd.DataFrame(rows)


def _format_rep_events(profile: dict, max_items: int = 3) -> str:
    events = profile.get("representative_events", [])
    if not events:
        return "<semua token UNK/PAD>"
    seen: dict[str, int] = {}
    for item in events:
        tpl = str(item.get("template", "<UNK>"))
        seen[tpl] = seen.get(tpl, 0) + 1
    top = sorted(seen.items(), key=lambda kv: -kv[1])[:max_items]
    return " || ".join(f"{cnt}x {tpl}" for tpl, cnt in top)


def _build_error_examples(profiles: list[dict]) -> pd.DataFrame:
    """Create grounded right/wrong cluster examples from the primary clustering's test profiles."""
    if not profiles:
        return pd.DataFrame(columns=["verdict", "cluster", "cluster_name", "cluster_family", "cluster_size",
                                     "cluster_alert_rate", "unk_token_share", "top_alert_tags",
                                     "representative_events", "reason"])
    total = sum(int(p["size"]) for p in profiles)
    base_rate = sum(float(p["alert_window_rate"]) * int(p["size"]) for p in profiles) / max(total, 1)
    by_alert = sorted(profiles, key=lambda p: -float(p["alert_window_rate"]))
    clean = sorted((p for p in profiles
                    if float(p["alert_window_rate"]) < base_rate / 2 and float(p.get("unk_token_share", 0.0)) < 0.5),
                   key=lambda p: -int(p["size"]))
    noisy = sorted((p for p in profiles if float(p.get("unk_token_share", 0.0)) > 0.5), key=lambda p: -int(p["size"]))
    mixed = sorted((p for p in profiles if base_rate <= float(p["alert_window_rate"]) < 0.5),
                   key=lambda p: -int(round(float(p["size"]) * float(p["alert_window_rate"]))))
    weak = sorted((p for p in profiles if float(p["alert_window_rate"]) < base_rate),
                  key=lambda p: -int(round(float(p["size"]) * float(p["alert_window_rate"]))))

    used: set[int] = set()

    def take(pool: list[dict]) -> dict | None:
        for candidate in pool:
            cid = int(candidate["cluster"])
            if cid not in used:
                used.add(cid)
                return candidate
        return None

    specs: list[tuple[str, dict, str]] = []
    p = take(by_alert)
    if p:
        n_alert = int(round(float(p["size"]) * float(p["alert_window_rate"])))
        specs.append(("berhasil_alert", p,
                      f"Alert rate tertinggi di antara cluster uji ({100*float(p['alert_window_rate']):.1f}%, "
                      f"{n_alert} dari {int(p['size'])} jendela)"))
    p = take(clean)
    if p:
        specs.append(("berhasil_normal", p,
                      f"Cluster besar dengan alert jauh di bawah rata-rata ({100*float(p['alert_window_rate']):.2f}% "
                      f"pada {int(p['size'])} jendela)"))
    p = take(noisy)
    if p:
        n_alert = int(round(float(p["size"]) * float(p["alert_window_rate"])))
        specs.append(("tercampur_unk", p,
                      f"Cluster terbesar dengan mayoritas token UNK ({100*float(p['unk_token_share']):.1f}%), "
                      f"berisi {n_alert} jendela alert"))
    p = take(mixed)
    if p:
        n_alert = int(round(float(p["size"]) * float(p["alert_window_rate"])))
        specs.append(("tercampur_alert", p,
                      f"Bercampur: {n_alert} alert ({100*float(p['alert_window_rate']):.1f}%) "
                      f"dalam {int(p['size'])} jendela"))
    p = take(weak)
    if p:
        specs.append(("terlewat_alert", p,
                      f"Alert di bawah rata-rata uji ({100*float(p['alert_window_rate']):.2f}% vs "
                      f"{100*base_rate:.2f}%), {100*float(p.get('unk_token_share', 0.0)):.1f}% token UNK"))

    rows = []
    for verdict, p, reason in specs:
        cid = int(p["cluster"])
        rows.append({
            "verdict": verdict,
            "cluster": cid,
            "cluster_name": p.get("cluster_name", f"Cluster {cid}"),
            "cluster_family": p.get("cluster_family", ""),
            "cluster_size": int(p["size"]),
            "cluster_alert_rate": float(p["alert_window_rate"]),
            "unk_token_share": float(p.get("unk_token_share", float("nan"))),
            "top_alert_tags": " | ".join(f"{t['tag']}:{t['count']}" for t in p.get("top_alert_tags", [])),
            "representative_events": _format_rep_events(p),
            "reason": reason,
        })
    return pd.DataFrame(rows)


def _plot_dl_vs_baselines(results: dict, out_path: Path) -> None:
    dl = results["dl"]
    detail = dl["baselines"]["detail"]
    rows = [
        ("LSTM", 100 * dl["lstm"]["test"]["top1"], 100 * dl["lstm"]["test_unk_free"]["top1"],
         100 * dl["lstm"]["test"]["top1_on_changes"], 100 * dl["lstm"]["test_unk_free"]["top1_on_changes"]),
        ("GRU", 100 * dl["gru"]["test"]["top1"], 100 * dl["gru"]["test_unk_free"]["top1"],
         100 * dl["gru"]["test"]["top1_on_changes"], 100 * dl["gru"]["test_unk_free"]["top1_on_changes"]),
        ("Bigram", 100 * detail["test_all"]["bigram"]["top1"], 100 * detail["test_unk_free"]["bigram"]["top1"],
         100 * detail["test_all"]["bigram"]["top1_on_changes"], 100 * detail["test_unk_free"]["bigram"]["top1_on_changes"]),
        ("Repeat-last", 100 * detail["test_all"]["repeat_last"]["top1"], 100 * detail["test_unk_free"]["repeat_last"]["top1"],
         100 * detail["test_all"]["repeat_last"]["top1_on_changes"], 100 * detail["test_unk_free"]["repeat_last"]["top1_on_changes"]),
    ]
    df = pd.DataFrame(rows, columns=["Model", "Semua jendela", "Tanpa UNK", "Berubah (semua)", "Berubah (tanpa UNK)"])

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8))
    x = np.arange(len(df))
    w = 0.36
    b1 = axes[0].bar(x - w / 2, df["Semua jendela"], width=w, label="Semua jendela", color="#4C78A8")
    b2 = axes[0].bar(x + w / 2, df["Tanpa UNK"], width=w, label="Bebas UNK", color="#72B7B2")
    axes[0].bar_label(b1, fmt="%.1f%%", fontsize=8, padding=2)
    axes[0].bar_label(b2, fmt="%.1f%%", fontsize=8, padding=2)
    axes[0].set_ylim(85, 102)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(df["Model"])
    axes[0].set_ylabel("Akurasi Top-1 (%)")
    axes[0].set_title("Akurasi Top-1 uji: semua posisi")
    axes[0].legend(fontsize=8.5)

    b3 = axes[1].bar(x - w / 2, df["Berubah (semua)"], width=w, label="Semua jendela", color="#F58518")
    b4 = axes[1].bar(x + w / 2, df["Berubah (tanpa UNK)"], width=w, label="Bebas UNK", color="#E45756")
    axes[1].bar_label(b3, fmt="%.1f%%", fontsize=8, padding=2)
    axes[1].bar_label(b4, fmt="%.1f%%", fontsize=8, padding=2)
    axes[1].set_ylim(0, 56)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(df["Model"])
    axes[1].set_ylabel("Akurasi Top-1 posisi berubah (%)")
    axes[1].set_title("Akurasi hanya saat event berubah")
    axes[1].legend(fontsize=8.5)

    fig.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def _plot_eval_overview(results: dict, fam_df: pd.DataFrame, out_path: Path) -> None:
    dl = results["dl"]
    detail = dl["baselines"]["detail"]
    fig, axes = plt.subplots(2, 2, figsize=(13.0, 9.0))

    # Panel 1: DL vs Bigram on UNK-free & change positions
    ax = axes[0, 0]
    labels = ["LSTM", "GRU", "Bigram", "Repeat-last"]
    vals_chg = [
        100 * dl["lstm"]["test_unk_free"]["top1_on_changes"],
        100 * dl["gru"]["test_unk_free"]["top1_on_changes"],
        100 * detail["test_unk_free"]["bigram"]["top1_on_changes"],
        100 * detail["test_unk_free"]["repeat_last"]["top1_on_changes"],
    ]
    bars = ax.bar(labels, vals_chg, color=["#4C78A8", "#72B7B2", "#F58518", "#BAB0AC"])
    ax.bar_label(bars, fmt="%.1f%%", fontsize=8.5, padding=2)
    ax.set_ylim(0, 56)
    ax.set_ylabel("Akurasi (%)")
    ax.set_title("Next-event pada perubahan event (uji bebas UNK)")

    # Panel 2: Clustering NMI tag alert across representations
    ax = axes[0, 1]
    km_rows = [r for r in results["clustering"] if r["algorithm"] == "MiniBatchKMeans"]
    label = {"bow": "BoW", "tfidf_svd": "TF-IDF+SVD", "lstm": "LSTM", "gru": "GRU"}
    x_rep = [f"{label.get(r['representation'], r['representation'])}\n(k={int(r['k'])})" for r in km_rows]
    nmi_vals = [r["nmi_alert_tag"] for r in km_rows]
    bars = ax.bar(x_rep, nmi_vals, color="#4C78A8")
    best_deep = results.get("clustering_summary", {}).get("best_deep_representation", "lstm")
    ax.axhline(results["sanity"]["shuffled_label_nmi"][best_deep]["alert_tag"], color="#E45756",
               linestyle="--", linewidth=1.2, label="Acak (sanity)")
    ax.bar_label(bars, fmt="%.3f", fontsize=8.5, padding=2)
    ax.set_ylim(0, max(nmi_vals) * 1.35)
    ax.set_ylabel("NMI terhadap tag alert")
    ax.set_title("Kesesuaian cluster dengan tag alert (test)")
    ax.legend(fontsize=8.5)

    # Panel 3: Pattern mining lift stability
    ax = axes[1, 0]
    holdout = results["patterns"]["checks"]["temporal_holdout"]
    matched = results["patterns"]["checks"]["time_matched_control"]
    p_labels = ["Aturan teratas\n(penuh)", "Kontrol sebulan\n(median top-20)", "Hold-out akhir 30%\n(median top-20)"]
    p_vals = [results["patterns"]["top_rules"][0]["lift"], matched["top20_median_lift"], holdout["top20_median_lift_late"]]
    bars = ax.bar(p_labels, p_vals, color="#72B7B2")
    ax.axhline(1.0, color="#1F2933", linestyle="--", linewidth=1.0, label="Netral (lift = 1)")
    ax.bar_label(bars, fmt="%.2f", fontsize=8.5, padding=2)
    ax.set_ylim(0, 2.35)
    ax.set_ylabel("Lift (maksimum teoretis 2,0)")
    ax.set_title("Stabilitas lift aturan pra-alert")
    ax.legend(fontsize=8.5)

    # Panel 4: Named cluster families share & alert rate
    ax = axes[1, 1]
    fam_sorted = fam_df.sort_values("n_windows")
    y_pos = np.arange(len(fam_sorted))
    bars = ax.barh(y_pos, 100.0 * fam_sorted["share"], color="#4C78A8", alpha=0.88)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(fam_sorted["cluster_family"], fontsize=8.5)
    for bar, row in zip(bars, fam_sorted.itertuples()):
        ax.text(bar.get_width() + 1.0, bar.get_y() + bar.get_height() / 2,
                f"{_fmt_idn(100*row.share, 1)}% (alert {_fmt_idn(100*row.alert_rate, 1)}%)",
                va="center", fontsize=8)
    ax.set_xlim(0, 88)
    ax.set_xlabel("Porsi jendela uji (%)")
    ax.set_title("Sebaran 6 keluarga cluster bernama pada data uji")

    fig.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def run(config_path: str = "configs/default.yaml", sample: bool = False, figures_only: bool = False) -> dict:
    cfg = load_config(config_path)
    set_seed(int(cfg["seed"]))
    log = get_logger("s07", cfg)
    names, _ = load_cluster_names()

    report_root = REPO_ROOT / "reports" / ("sample" if sample else "")
    tables, figures = report_root / "tables", report_root / "figures"
    tables.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)

    results_path = REPO_ROOT / "reports" / "results.json"
    results = json.loads(results_path.read_text(encoding="utf-8"))
    profiles = json.loads((REPO_ROOT / "artifacts" / "clusters" / "cluster_profiles.json").read_text(encoding="utf-8"))

    fam_df = family_summary(profiles)
    cov = alert_coverage_summary(profiles)

    if not figures_only:
        log.info("computing alert coverage and cluster family tables")
        pd.DataFrame([cov]).to_csv(tables / "eval_alert_coverage.csv", index=False)
        fam_df.to_csv(tables / "eval_cluster_families.csv", index=False)
        _build_error_examples(profiles).to_csv(tables / "eval_error_examples.csv", index=False)

        meta_path = REPO_ROOT / "data" / "processed" / "windows_meta.parquet"
        parsed_path = REPO_ROOT / "data" / "interim" / "parsed.parquet"
        hand = np.load(REPO_ROOT / "handoff" / "windows.npz")
        windows = {sp: hand[f"X_{sp}"] for sp in ("val", "test")}
        eval_cfg = cfg.get("evaluation", {})
        _, loss_dist_df = _compute_loss_distributions(windows, int(eval_cfg.get("loss_batch_size", 4096)))
        loss_dist_df.to_csv(tables / "eval_dl_loss_distribution.csv", index=False)

        pending_local = []
        if meta_path.is_file():
            log.info("windows_meta.parquet found; computing full anomaly AUROC and tag separation")
            meta = pd.read_parquet(meta_path)
            test_meta = meta.loc[meta["split"] == "test"].reset_index(drop=True)
            val_meta = meta.loc[meta["split"] == "val"].reset_index(drop=True)
            best_deep = results.get("clustering_summary", {}).get("best_deep_representation", "lstm")
            bundle = joblib.load(REPO_ROOT / "artifacts" / "clusters" / f"kmeans_{best_deep}.joblib")
            # Tag separation on full test split using OOV-backoff embeddings of the primary representation
            emb_test_path = REPO_ROOT / "artifacts" / "embeddings" / f"{best_deep}_test_oov.npy"
            if emb_test_path.is_file():
                test_clusters = bundle["model"].predict(bundle["scaler"].transform(np.load(emb_test_path)))
                sep = tag_separation(test_clusters, test_meta["alert_tag"].astype(str).to_numpy(), names)
                sep["scope"] = "full_test_71216"
                sep.to_csv(tables / "eval_tag_separation.csv", index=False)
            # Anomaly AUROC on val and test
            anom_rows = []
            for split_name, frame in (("val", val_meta), ("test", test_meta)):
                alert = frame["has_alert"].to_numpy(dtype=bool)
                unk_share = (windows[split_name] == UNK).mean(axis=1)
                for m_name in MODELS:
                    model = _load_model(m_name)
                    scores = _mean_window_loss(model, windows[split_name], int(eval_cfg.get("loss_batch_size", 4096)))
                    for subset, mask in (("all", np.ones(len(alert), dtype=bool)), ("unk_free", unk_share == 0)):
                        if len(np.unique(alert[mask])) >= 2:
                            anom_rows.append({"scorer": m_name, "split": split_name, "subset": subset,
                                              **anomaly_scores(scores[mask], alert[mask])})
            pd.DataFrame(anom_rows).to_csv(tables / "eval_anomaly_score.csv", index=False)
        else:
            log.info("windows_meta.parquet absent; computing tag separation on umap_sample.npz (29,976 stratified test windows)")
            umap_data = np.load(REPO_ROOT / "artifacts" / "clusters" / "umap_sample.npz")
            sep = tag_separation(umap_data["cluster"], umap_data["alert_tag"].astype(str), names)
            sep["scope"] = f"umap_sample_{len(umap_data['cluster'])}"
            sep.to_csv(tables / "eval_tag_separation.csv", index=False)
            pending_local.append("eval_anomaly_score.csv & eval_val_vs_test.csv require data/processed/windows_meta.parquet")

        if not parsed_path.is_file():
            pending_local.append("eval_window_size_sensitivity.csv requires data/interim/parsed.parquet")

        build_final_summary(results, profiles).to_csv(tables / "final_summary.csv", index=False)

        results["evaluation"] = {
            "selected_model": min(MODELS, key=lambda n: results["dl"][n]["val"]["loss"]),
            "selection_rule": "lowest validation loss",
            "alert_coverage": cov,
            "cluster_families": fam_df.to_dict("records"),
            "dl_loss_distribution": loss_dist_df.to_dict("records"),
            "tag_separation_scope": "full_test_71216" if meta_path.is_file() else "umap_sample_29976",
            "pending_local_data": pending_local,
        }
        problems = check_results_schema(results)
        if problems:
            raise SystemExit("results.json fails the schema check:\n" + "\n".join(problems))
        if not sample:
            results_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    _plot_dl_vs_baselines(results, figures / "eval_dl_vs_baselines.png")
    _plot_eval_overview(results, fam_df, figures / "eval_overview.png")
    log.info("evaluation outputs written")
    return results.get("evaluation", {})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/default.yaml")
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--figures", action="store_true", help="only redraw evaluation figures")
    args = parser.parse_args()
    out = run(args.config, args.sample, args.figures)
    print(json.dumps({"selected_model": out.get("selected_model"),
                      "pending_local_data": out.get("pending_local_data")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
