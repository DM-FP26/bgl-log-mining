"""S09: collect every reported number, then render the Indonesian documents from templates.

    python scripts/s09_build_report_data.py            # write report_data.md, FIGURES-INDEX.md and documents
    python scripts/s09_build_report_data.py --force    # also overwrite documents that already exist
    python scripts/s09_build_report_data.py --check    # report documents that differ from their template

Templates live in docs/templates/. A template placeholder without a value is an error, so no number can
be typed by hand. Humans polishing a rendered document should not re-run with --force afterwards.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from bgllog.io import REPO_ROOT, load_config

DOCUMENTS = {  # template name -> output path
    "laporan-draft.md": "reports/laporan-draft.md",
    "defense-pack-id.md": "docs/defense-pack-id.md",
    "mock-viva.md": "docs/mock-viva.md",
    "README.md": "README.md",
}
PLACEHOLDER = re.compile(r"\{\{([a-z0-9_]+)\}\}")
FIGURES = [  # file, Indonesian caption, report section
    ("eda_alert_ratio.png", "Rasio baris alert dan non-alert", "4.1"),
    ("eda_alert_tags.png", "Tag alert terbanyak", "4.1"),
    ("eda_lines_per_day.png", "Jumlah baris log per hari", "4.1"),
    ("eda_alert_bursts.png", "Ukuran gerombolan alert", "4.1"),
    ("eda_level_by_alert.png", "Level pesan terhadap status alert", "4.1"),
    ("eda_component.png", "Sebaran komponen", "4.1"),
    ("eda_top_nodes.png", "Node dengan baris terbanyak", "4.1"),
    ("eda_msg_length.png", "Panjang pesan", "4.1"),
    ("prep_window_diagram.png", "Ilustrasi jendela geser", "3.3"),
    ("prep_template_frequency.png", "Frekuensi template", "4.2"),
    ("prep_templates_per_component.png", "Jumlah template per komponen", "4.2"),
    ("prep_window_alert_ratio.png", "Persentase jendela ber-alert per split", "4.2"),
    ("prep_unk_ratio.png", "Event tak dikenal per split", "4.2"),
    ("pat_support_confidence.png", "Support dan confidence aturan asosiasi", "4.3"),
    ("pat_top_rules_lift.png", "Aturan asosiasi teratas", "4.3"),
    ("pat_top_seq_patterns.png", "Pola berurutan teratas", "4.3"),
    ("dl_loss_curves.png", "Kurva loss LSTM dan GRU", "4.4"),
    ("clu_k_sweep.png", "Pemilihan jumlah klaster pada data validasi", "4.5"),
    ("clu_representation_comparison.png", "Silhouette validasi tiap representasi", "4.5"),
    ("clu_umap_clusters.png", "Peta UMAP data uji menurut klaster dan status alert", "4.5"),
    ("clu_umap_alerts.png", "Peta UMAP data uji menurut status alert", "4.5"),
    ("clu_cluster_alert_rate.png", "Proporsi jendela ber-alert tiap klaster", "4.5"),
    ("clu_confusion_tag_vs_cluster.png", "Komposisi tag alert tiap klaster", "4.5"),
    ("eval_overview.png", "Ringkasan evaluasi", "4.6"),
    ("eval_dl_vs_baselines.png", "Model sekuens dibanding baseline", "4.6"),
    ("eval_loss_alert_vs_normal.png", "Sebaran loss jendela alert dan non-alert", "4.6"),
    ("app_ringkasan.png", "Aplikasi: halaman Ringkasan", "4.8"),
    ("app_eda.png", "Aplikasi: halaman Eksplorasi Data", "4.8"),
    ("app_klaster.png", "Aplikasi: halaman Penjelajah Klaster", "4.8"),
    ("app_pola.png", "Aplikasi: halaman Pola", "4.8"),
    ("app_coba_model.png", "Aplikasi: halaman Coba Model", "4.8"),
    ("app_coba_model_hasil.png", "Aplikasi: profil klaster dan pola pada Coba Model", "4.8"),
    ("app_tentang.png", "Aplikasi: halaman Tentang & Batasan", "4.8"),
]


def num(value: float, digits: int = 0) -> str:
    return f"{value:,.{digits}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def pct(value: float, digits: int = 1) -> str:
    return num(100 * value, digits) + "%"


def md_table(header: list[str], rows: list[list[str]]) -> str:
    cells = [[str(c).replace("|", "\\|") for c in row] for row in rows]
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
                     + ["| " + " | ".join(row) + " |" for row in cells])


def unk_events_table() -> pd.DataFrame:
    """Most frequent out-of-vocabulary templates in the test period (cached; needs parsed.parquet)."""
    path = REPO_ROOT / "reports" / "tables" / "eval_unk_top_events_test.csv"
    if path.is_file():
        return pd.read_csv(path)
    meta = pd.read_parquet(REPO_ROOT / "data" / "processed" / "windows_meta.parquet")
    test = meta[meta["split"] == "test"]
    ids = pd.read_parquet(REPO_ROOT / "data" / "interim" / "parsed.parquet", columns=["event_id"])["event_id"]
    span = ids.iloc[int(test["start_line"].min()): int(test["end_line"].max()) + 1]
    vocab = json.loads((REPO_ROOT / "artifacts" / "vocab.json").read_text(encoding="utf-8"))["event_to_index"]
    unknown = span[~span.isin([int(k) for k in vocab])]
    templates = pd.read_csv(REPO_ROOT / "data" / "processed" / "templates.csv").set_index("event_id")["template"]
    table = unknown.value_counts().head(10).rename_axis("event_id").reset_index(name="test_lines")
    table["share_of_unknown_lines"] = table["test_lines"] / len(unknown)
    table["template"] = templates.reindex(table["event_id"]).to_numpy()
    table.to_csv(path, index=False)
    return table


def collect() -> dict[str, tuple[str, str]]:
    """Every value used by the templates as ``name -> (formatted value, meaning and source)``."""
    results = json.loads((REPO_ROOT / "reports" / "results.json").read_text(encoding="utf-8"))
    cfg = load_config()
    tables = REPO_ROOT / "reports" / "tables"
    out: dict[str, tuple[str, str]] = {}

    def add(name: str, value: str, meaning: str) -> None:
        out[name] = (value, meaning)

    data, dirty = results["dataset"], results["dirty_data"]
    prep, split = results["preprocessing"], results["preprocessing"]["per_split"]
    for key, meaning in [("n_lines", "baris log"), ("n_alert_lines", "baris alert"), ("n_templates", "template"),
                         ("n_windows", "jendela"), ("n_windows_with_alert", "jendela ber-alert"),
                         ("window_size", "ukuran jendela"), ("window_step", "langkah jendela"),
                         ("n_distinct_nodes", "node berbeda"), ("n_distinct_components", "komponen berbeda"),
                         ("n_distinct_levels", "level berbeda"), ("n_distinct_alert_tags", "tag alert berbeda"),
                         ("fatal_level_lines", "baris level FATAL"),
                         ("fatal_level_not_alert", "baris FATAL bukan alert")]:
        add(key, num(data[key]), f"{meaning} (results.json dataset)")
    add("alert_ratio", pct(data["alert_line_ratio"], 2), "porsi baris alert")
    add("fatal_not_alert_ratio", pct(data["fatal_level_not_alert"] / data["fatal_level_lines"]), "FATAL bukan alert")
    add("median_chars", num(data["median_message_chars"]), "median panjang pesan (karakter)")
    add("max_chars", num(data["max_message_chars"]), "panjang pesan maksimum")
    add("date_first", data["first_timestamp_utc"][:10], "tanggal pertama (UTC)")
    add("date_last", data["last_timestamp_utc"][:10], "tanggal terakhir (UTC)")
    bursts = data["alert_bursts"]
    add("n_bursts", num(bursts["n_bursts"]), "gerombolan alert")
    add("burst_median", num(bursts["median_burst_size"]), "median ukuran gerombolan")
    add("burst_max", num(bursts["max_burst_size"]), "gerombolan terbesar")
    add("burst_share10", pct(bursts["share_alerts_in_bursts_ge10"]), "alert dalam gerombolan >= 10 baris")
    for key in ("empty_content", "non_ascii_lines", "duplicate_lines", "node_is_dash_NULL_or_UNKNOWN",
                "missing_node_repeat_field", "n_time_gaps_over_1h", "malformed_lines",
                "alert_tags_with_fewer_than_100_lines", "timestamps_out_of_order"):
        add(key.lower(), num(dirty[key]), f"audit data kotor: {key}")
    for key in ("n_unique_messages", "templates_covering_99pct_lines", "singleton_templates",
                "vocab_size_incl_pad_unk", "lines_changed_by_cleaning", "gap_windows"):
        add(key.lower(), num(prep[key]), f"pra-pemrosesan: {key}")
    for part, row in split.items():
        add(f"n_{part}", num(row["n_windows"]), f"jendela {part}")
        add(f"alert_{part}", pct(row["alert_window_ratio"], 2), f"jendela ber-alert {part}")
        add(f"unk_{part}", pct(row["unk_ratio"], 1 if part != "train" else 3), f"token UNK {part}")
        add(f"unkfree_{part}", num(row["n_windows_unk_free"]), f"jendela {part} tanpa UNK")
        add(f"unkfree_alert_{part}", num(row["n_alert_windows_unk_free"]), f"jendela alert {part} tanpa UNK")
        add(f"date_{part}_first", datetime.fromtimestamp(row["first_ts"], timezone.utc).strftime("%Y-%m-%d"), f"awal {part}")
        add(f"date_{part}_last", datetime.fromtimestamp(row["last_ts"], timezone.utc).strftime("%Y-%m-%d"), f"akhir {part}")
    for key, value in cfg["windows"]["split"].items():
        add(f"split_{key}", pct(value, 0), f"porsi split {key}")

    # deep learning
    dl = results["dl"]
    base = dl["baselines"]["detail"]
    for name in ("lstm", "gru"):
        row = dl[name]
        add(f"{name}_params", num(row["n_params"]), f"parameter {name}")
        add(f"{name}_epochs", num(row["epochs_trained"]), f"epoch {name}")
        add(f"{name}_best_epoch", num(row["best_epoch"]), f"epoch terbaik {name}")
        add(f"{name}_seconds", num(row["training_seconds"], 1), f"detik pelatihan {name}")
        add(f"{name}_val_loss", num(row["val"]["loss"], 3), f"loss validasi {name}")
        add(f"{name}_val_top1", pct(row["val"]["top1"]), f"top-1 validasi {name}")
        for part in ("test", "test_unk_free"):
            for metric in ("top1", "top5", "top1_on_changes"):
                add(f"{name}_{part}_{metric}", pct(row[part][metric]), f"{name} {part} {metric}")
            add(f"{name}_{part}_loss", num(row[part]["loss"], 3), f"{name} {part} loss")
            add(f"{name}_{part}_perplexity", num(row[part]["perplexity"], 3), f"{name} {part} perplexity")
    for part, label in (("test_all", "test"), ("test_unk_free", "test_unk_free"), ("val_all", "val")):
        for name in ("bigram", "repeat_last", "most_frequent"):
            for metric in ("top1", "top1_on_changes"):
                add(f"{name}_{label}_{metric}", pct(base[part][name][metric]), f"baseline {name} {part} {metric}")
    names = {"lstm": "LSTM", "gru": "GRU", "bigram": "Bigram", "repeat_last": "Ulang event terakhir"}
    dl_rows = []
    for name, label in names.items():
        prefix = [f"{name}_test", f"{name}_test_unk_free"]
        dl_rows.append([label] + [out[f"{p}_{m}"][0] for p in prefix for m in ("top1", "top1_on_changes")])
    add("tabel_dl", md_table(["Model", "Top-1 (semua)", "Top-1 saat berubah (semua)", "Top-1 (tanpa UNK)",
                              "Top-1 saat berubah (tanpa UNK)"], dl_rows), "tabel perbandingan model")

    # patterns
    patterns = results["patterns"]
    for key in ("n_prealert_windows", "n_control_windows", "n_itemsets", "n_rules", "n_sequential_patterns", "items_used"):
        add(key, num(patterns[key]), f"pola: {key}")
    add("dropped_prealert", num(patterns["prealert_counts"]["dropped_contain_alert"]), "jendela pra-alert dibuang")
    for key, value in patterns["thresholds_used"].items():
        add(f"pat_{key}", num(value, 2 if isinstance(value, float) else 0), f"ambang pola {key}")
    checks = patterns["checks"]
    add("stab_top20", num(checks["stability_seed43"]["top20_in_top20_again"]), "aturan stabil di 20 teratas")
    add("stab_found", num(checks["stability_seed43"]["top20_found_anywhere_again"]), "aturan ditemukan kembali")
    add("hold_lift", num(checks["temporal_holdout"]["top20_median_lift_late"], 2), "median lift periode akhir")
    add("hold_share", pct(checks["temporal_holdout"]["top20_share_lift_ge_min_lift_late"], 0), "aturan lolos periode akhir")
    add("matched_lift", num(checks["time_matched_control"]["top20_median_lift"], 2), "median lift kontrol sepadan waktu")
    add("share_error_rules", pct(checks["share_top_rules_with_error_level_template"], 0), "aturan teratas memuat level error")
    tags = checks["time_composition"]["pre_alert_by_tag"]
    top_tag = max(tags, key=tags.get)
    add("top_pre_tag", top_tag, "tag terbanyak setelah jendela pra-alert")
    add("top_pre_tag_n", num(tags[top_tag]), "jumlahnya")
    top_rule = patterns["top_rules"][0]
    add("rule1_text", top_rule["antecedent"], "aturan teratas")
    add("rule1_support", pct(top_rule["support"]), "support aturan teratas (seluruh jendela)")
    add("rule1_pre_share", pct(top_rule["support"] * (patterns["n_prealert_windows"] + patterns["n_control_windows"])
                               / patterns["n_prealert_windows"]), "porsi jendela pra-alert yang tercakup")
    add("rule1_conf", pct(top_rule["confidence"], 0), "confidence aturan teratas")
    add("rule1_lift", num(top_rule["lift"], 1), "lift aturan teratas")
    seq = patterns["top_seq_patterns"][0]
    add("seq1_pre", pct(seq["support_pre"]), "support pra-alert pola berurutan teratas")
    add("seq1_ctrl", pct(seq["support_ctrl"]), "support kontrol pola berurutan teratas")
    add("tabel_aturan", md_table(["Isi jendela (antecedent)", "Support", "Confidence", "Lift"], [
        [" + ".join(f"`{x}`" for x in r["antecedent"].split(" | ")), pct(r["support"]), pct(r["confidence"], 0), num(r["lift"], 1)]
        for r in patterns["top_rules"][:5]]), "tabel aturan teratas")
    add("tabel_sekuens", md_table(["Urutan event", "Support pra-alert", "Support kontrol"], [
        [" → ".join(f"`{x}`" for x in r["pattern"].split(" -> ")), pct(r["support_pre"]), pct(r["support_ctrl"])]
        for r in patterns["top_seq_patterns"][:5]]), "tabel pola berurutan")

    # clustering
    rows = results["clustering"]
    validation = results["clustering_summary"]["validation"]
    labels = {"bow": "Bag-of-events", "tfidf_svd": "TF-IDF+SVD", "lstm": "LSTM", "gru": "GRU"}
    kmeans = {r["representation"]: r for r in rows if r["algorithm"] == "MiniBatchKMeans"}
    hdb = next(r for r in rows if r["algorithm"] == "HDBSCAN")
    for name, row in kmeans.items():
        add(f"{name}_k", num(row["k"]), f"k {name}")
        for metric in ("silhouette", "davies_bouldin"):
            add(f"{name}_{metric}", num(row[metric], 3), f"{metric} uji {name}")
        add(f"{name}_ch", num(row["calinski_harabasz"]), f"Calinski-Harabasz uji {name}")
        add(f"{name}_nmi", num(row["nmi_alert_tag"], 3), f"NMI tag uji {name} (seed 42)")
        add(f"{name}_ari", num(row["ari_alert_tag"], 3), f"ARI tag uji {name}")
        add(f"{name}_purity", pct(row["purity_alert"]), f"purity uji {name}")
        add(f"{name}_seed_nmi", f"{num(row['nmi_alert_mean'], 3)} ± {num(row['nmi_alert_std'], 3)}", f"NMI alert biner 3 seed {name}")
        add(f"{name}_seed_ari", f"{num(row['ari_alert_mean'], 3)} ± {num(row['ari_alert_std'], 3)}", f"ARI alert biner 3 seed {name}")
        add(f"{name}_val_sil", num(validation[name]["silhouette"], 3), f"silhouette validasi {name}")
        add(f"{name}_val_nmi", num(validation[name]["nmi_alert_tag"], 3), f"NMI tag validasi {name}")
    add("tabel_klaster_val", md_table(["Representasi", "k", "Silhouette validasi", "NMI tag validasi"], [
        [labels[n], out[f"{n}_k"][0], out[f"{n}_val_sil"][0], out[f"{n}_val_nmi"][0]] for n in labels]), "tabel validasi")
    add("tabel_klaster_uji", md_table(
        ["Representasi", "k", "Silhouette", "Davies–Bouldin", "Calinski–Harabasz", "NMI tag", "ARI tag", "Purity"],
        [[labels[n]] + [out[f"{n}_{m}"][0] for m in ("k", "silhouette", "davies_bouldin", "ch", "nmi", "ari", "purity")]
         for n in labels]), "tabel uji K-Means")
    add("tabel_seed", md_table(["Representasi", "NMI alert (rata-rata ± SD)", "ARI alert (rata-rata ± SD)"], [
        [labels[n], out[f"{n}_seed_nmi"][0], out[f"{n}_seed_ari"][0]] for n in labels]), "tabel 3 seed")
    add("k_max", num(max(cfg["clustering"]["k_values"])), "k terbesar yang dicoba")
    add("hdb_k", num(hdb["k"]), "klaster HDBSCAN")
    add("hdb_noise", pct(hdb["noise_ratio"], 2), "noise HDBSCAN")
    add("hdb_nmi", num(hdb["nmi_alert_tag"], 3), "NMI tag HDBSCAN")
    add("hdb_silhouette", num(hdb["silhouette"], 3), "silhouette HDBSCAN")
    add("shuffled_nmi_max", num(max(v["alert_tag"] for v in results["sanity"]["shuffled_label_nmi"].values()), 4),
        "NMI tag tertinggi dengan label diacak")
    add("majority_purity", pct(results["sanity"]["chance_baselines"]["test_purity_all_one_cluster"]), "purity satu klaster")

    # S07 evaluation
    evaluation = results["evaluation"]
    for row in evaluation["anomaly_score"]:
        add(f"auroc_{row['scorer']}_{row['split']}_{row['subset']}", num(row["auroc"], 3), "AUROC skor anomali")
        add(f"ap_{row['scorer']}_{row['split']}_{row['subset']}", num(row["average_precision"], 3), "average precision")
        add(f"base_{row['split']}_{row['subset']}", num(row["base_rate"], 3), "rasio dasar alert")
    add("tabel_anomali", md_table(["Skor", "Data", "Jendela", "AUROC", "Average precision", "Rasio dasar"], [
        [{"lstm": "Loss LSTM", "gru": "Loss GRU", "unk_share_only": "Porsi UNK saja"}[r["scorer"]],
         {"val": "validasi", "test": "uji"}[r["split"]], {"all": "semua", "unk_free": "tanpa UNK"}[r["subset"]],
         num(r["auroc"], 3), num(r["average_precision"], 3), num(r["base_rate"], 3)]
        for r in evaluation["anomaly_score"]]), "tabel skor anomali")
    coverage = evaluation["alert_coverage"]
    for key, value in coverage.items():
        add(f"cov_{key}", num(value), f"cakupan alert: {key}")
    add("cov_share", pct(coverage["alert_windows_in_mostly_alert_clusters"] / coverage["alert_windows"]),
        "alert uji yang masuk klaster mayoritas alert")
    sens = pd.DataFrame(evaluation["window_size_sensitivity"])
    sens = sens[sens["split"] == "test"]
    for row in sens.itertuples():
        add(f"sens_{row.representation}_{row.window_size}",
            f"{num(row.nmi_alert_tag_mean, 3)} ± {num(row.nmi_alert_tag_std, 3)}", "sensitivitas ukuran jendela, NMI tag uji")
    add("tabel_sensitivitas", md_table(["Ukuran jendela", "Bag-of-events", "TF-IDF+SVD", "LSTM"], [
        [num(size)] + [out[f"sens_{n}_{size}"][0] for n in ("bow", "tfidf_svd", "lstm")]
        for size in sorted(sens["window_size"].unique())]), "tabel sensitivitas")
    separation = pd.read_csv(tables / "eval_tag_separation.csv").set_index("alert_tag")
    for tag in ("KERNTERM", "KERNMC", "APPSEV", "APPRES", "APPTO"):
        for metric in ("recall", "precision", "f1"):
            add(f"tag_{tag.lower()}_{metric}", num(separation.at[tag, metric], 3), f"{metric} tag {tag}")
        add(f"tag_{tag.lower()}_n", num(separation.at[tag, "n_windows"]), f"jendela uji tag {tag}")
    profiles = pd.read_csv(tables / "cluster_profiles.csv").set_index("cluster")
    unk_share = json.loads((REPO_ROOT / "artifacts" / "demo_samples.json").read_text(encoding="utf-8"))["cluster_unk_share"]
    for cluster in (20, 24, 30, 34, 38, 43):
        add(f"c{cluster}_size", num(profiles.at[cluster, "size"]), f"ukuran klaster {cluster}")
        add(f"c{cluster}_alert", pct(profiles.at[cluster, "alert_window_rate"]), f"rasio alert klaster {cluster}")
        add(f"c{cluster}_unk", pct(unk_share[str(cluster)]), f"porsi UNK klaster {cluster}")
    add("n_clusters_used", num(len(profiles)), "klaster LSTM yang terisi pada data uji")
    unk = unk_events_table()
    add("tabel_unk", md_table(["Template (tidak dikenal)", "Baris pada periode uji", "Porsi dari baris UNK"], [
        [f"`{r.template}`", num(r.test_lines), pct(r.share_of_unknown_lines)] for r in unk.head(5).itertuples()]),
        "tabel event UNK terbanyak (eval_unk_top_events_test.csv)")
    add("unk_top2_share", pct(float(np.sum(unk["share_of_unknown_lines"].head(2)))), "porsi dua template UNK teratas")

    # environment
    env = json.loads((REPO_ROOT / "handoff" / "results" / "lstm" / "env.json").read_text(encoding="utf-8"))
    add("train_gpu", env["gpu_name"], "GPU pelatihan")
    add("train_python", env["python"], "Python pelatihan")
    add("train_torch", env["torch"], "PyTorch pelatihan")
    add("analysis_python", results["env"]["python"], "Python analisis")
    add("analysis_torch", results["env"]["torch"], "PyTorch analisis")
    train_cfg = load_config("configs/train.yaml")
    for section in ("model", "train"):
        for key, value in train_cfg[section].items():
            add(f"cfg_{key}", str(value).replace(".", ",") if isinstance(value, float) else str(value),
                f"configs/train.yaml {section}.{key}")
    for key in ("depth", "sim_th"):
        add(f"drain_{key}", str(cfg["parsing"]["drain"][key]).replace(".", ","), f"Drain3 {key}")
    add("seed", str(cfg["seed"]), "seed")
    add("burst_gap", num(cfg["patterns"]["burst_gap_seconds"]), "jeda gerombolan (detik)")
    add("control_margin", num(cfg["patterns"]["control_margin_minutes"]), "jarak kontrol (menit)")
    add("hdb_subsample", num(cfg["clustering"]["hdbscan"]["subsample"]), "subsampel HDBSCAN")
    add("hdb_min_size", num(cfg["clustering"]["hdbscan"]["min_cluster_size"]), "min_cluster_size HDBSCAN")
    return out


def render(template: str, values: dict) -> str:
    missing = sorted({m for m in PLACEHOLDER.findall(template) if m not in values})
    if missing:
        raise KeyError("no value for placeholders: " + ", ".join(missing))
    return PLACEHOLDER.sub(lambda m: values[m.group(1)][0], template)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default="configs/default.yaml")
    parser.add_argument("--sample", action="store_true", help="render in memory only; write nothing")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    values = collect()
    rendered = {output: render((REPO_ROOT / "docs" / "templates" / name).read_text(encoding="utf-8"), values)
                for name, output in DOCUMENTS.items()}
    missing = [file for file, _, _ in FIGURES if not (REPO_ROOT / "reports" / "figures" / file).is_file()]
    if missing:
        raise SystemExit("missing figures: " + ", ".join(missing))
    if args.sample:
        print(f"rendered {len(rendered)} documents with {len(values)} values (nothing written)")
        return 0
    if args.check:
        differing = [o for o, text in rendered.items() if (REPO_ROOT / o).read_text(encoding="utf-8") != text]
        print("differs from template:", ", ".join(differing) if differing else "none")
        return 1 if differing else 0
    flat = [[name, value, meaning] for name, (value, meaning) in values.items() if "\n" not in value]
    (REPO_ROOT / "reports" / "report_data.md").write_text(
        "# Daftar angka laporan\n\nDibuat oleh `scripts/s09_build_report_data.py` dari `reports/results.json`, "
        "tabel di `reports/tables/`, dan berkas konfigurasi.\n\n" + md_table(["Nama", "Nilai", "Arti / sumber"], flat)
        + "\n", encoding="utf-8")
    (REPO_ROOT / "reports" / "FIGURES-INDEX.md").write_text(
        "# Indeks gambar\n\n" + md_table(["Berkas (reports/figures/)", "Keterangan", "Subbab"],
                                         [list(row) for row in FIGURES]) + "\n", encoding="utf-8")
    for output, text in rendered.items():
        path = REPO_ROOT / output
        if path.exists() and not args.force:
            print(f"kept existing {output} (use --force to overwrite)")
            continue
        path.write_text(text, encoding="utf-8")
        print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
