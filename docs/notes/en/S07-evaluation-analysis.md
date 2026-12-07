# S07. Evaluation and Analysis

## Execution
1. Defined descriptive Indonesian cluster names and 6 semantic families for all 48 `MiniBatchKMeans` (`lstm`, `k=48`) centroids in `configs/cluster_names.yaml`, backed by `load_cluster_names`, `format_cluster_label`, and `enrich_cluster_profiles` in `src/bgllog/clustering.py`.
2. Enriched S06 outputs via `python scripts/s06_cluster.py --refresh-names`, adding `cluster_name`, `cluster_family`, `unk_token_share`, and `unk_window_share` across all 23 active test clusters, generating `reports/tables/cluster_names_all48.csv`, and redrawing `clu_cluster_alert_rate.png`, `clu_cluster_sizes.png`, `clu_confusion_tag_vs_cluster.png`, and `clu_umap_clusters.png` with named labels.
3. Implemented `src/bgllog/evaluation.py` and `scripts/s07_evaluate.py` (reusing `bgllog.schema.check_results_schema`), then executed `python scripts/s07_evaluate.py` to generate `final_summary.csv`, `eval_alert_coverage.csv`, `eval_cluster_families.csv`, `eval_tag_separation.csv`, `eval_error_examples.csv`, `eval_dl_loss_distribution.csv`, `eval_dl_vs_baselines.png`, and `eval_overview.png`, and updated `reports/results.json["evaluation"]`.
4. Documented project limitations in `docs/limitations.md` and added unit tests in `tests/test_evaluation.py`.

## Key Results
- **DL vs Baselines (`eval_dl_vs_baselines.png`, `results.json`):** All-window test top-1 is 95.77% (LSTM), 96.03% (GRU), 96.27% (Bigram), 95.76% (Repeat-last). On UNK-free windows, LSTM (96.03%) and GRU (96.02%) beat Bigram (95.37%); on non-repeating transitions (`top1_on_changes`, UNK-free), LSTM (45.03%) and GRU (46.33%) clearly beat Bigram (30.10%).
- **Per-window loss shift (`eval_dl_loss_distribution.csv`):** Mean test loss (LSTM 0.5950, GRU 0.7117) correlates positively with window UNK ratio (`r = 0.2520` for LSTM, `0.3828` for GRU), whereas UNK-free test mean loss drops to 0.1755 (LSTM) and 0.1823 (GRU).
- **Alert coverage (`eval_alert_coverage.csv`):** Across all 71,216 test windows (6,005 with alerts, 8.43% base rate), only 1 of 23 active clusters (`#38 Kernel dihentikan (kernel terminated)`) is majority-alert (518/518 windows, 100%), capturing 8.63% of all test alert windows.
- **Semantic families (`eval_cluster_families.csv`):** *Kebisingan / Event Baru (UNK)* (`#34`) accounts for 61.60% (43,870 windows, 96.82% UNK tokens, 11.08% alerts); *Aktivitas Rutin & Pesan Kosong* (`#30, #17, #46, #16`) accounts for 15.09% (10,743 windows, 0% alerts); *Error Hardware / Memori Terkoreksi* (`#8, #36, #43, #6, #4, #23`) accounts for 14.51% (10,332 windows, 0.86% alerts).
- **48-centroid catalog (`cluster_names_all48.csv`):** 43 centroids are occupied in `train` (largest: `#28 Generating core dominan periode latih` with 166,829 train windows), 23 in `val`, 23 in `test`, and 5 centroids remain empty across all splits.
- **Tag separation on 29,976 stratified sample (`eval_tag_separation.csv`):** Only `KERNTERM` separates cleanly (`#38`, F1 = 0.9835); most other tags (`APPSEV` F1 = 0.1511, `KERNREC` F1 = 0.0226) collapse into `#34` (`UNK`).

## Caveats & Pending Local Data
`data/processed/windows_meta.parquet` and `data/interim/parsed.parquet` are not present in this local clone (gitignored). Consequently, `eval_tag_separation.csv` uses the 29,976-window stratified `umap_sample.npz` test sample, while `eval_anomaly_score.csv`, `eval_val_vs_test.csv`, and `eval_window_size_sensitivity.csv` are deferred until `BGL.log` is placed under `data/raw/` and `s01`–`s02` are run. No numbers were fabricated or copied unverified.
