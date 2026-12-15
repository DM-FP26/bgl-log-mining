# Report - BGL log mining (EDA-driven rebuild)

Single source of numbers: [`reports/results.json`](../../reports/results.json).
Docs map: [`MAP.md`](MAP.md). Pipeline flow: [`pipeline.md`](pipeline.md).
Scenario evidence cards: [`scenarios.md`](scenarios.md). Cluster naming:
[`cluster-names.md`](cluster-names.md). Decisions:
[`decisions/DECISION-LOG.md`](../decisions/DECISION-LOG.md). Indonesian version:
[`docs/report.md`](../report.md).

## Summary

The pipeline is complete: raw log → events → fixed windows → representation →
clusters → honest evaluation. EDA drove the parameters; the outcome is not a
flattering number but three documented negatives.

| item | value |
|---|---|
| dataset | BGL (Loghub), 4,747,963 lines, 348,460 alerts (7.34%), 215 days |
| published figures | match, 0.0000% difference |
| windows | 158,263 windows of 30 events, 8.81% positive |
| strongest validation model | bigram, top-1 0.8877 |
| GRU vs bigram | +0.84 points (bar +2.0) → **fails** |
| clusters vs labels (test) | binary NMI 0.0337; tag NMI 0.0731 (bars 0.05 / 0.10) → **fails** |
| pattern mining | **skipped** before test was touched |
| test evaluations | 1 (2026-12-13T21:27:52), lock `reports/tables/e5_test_lock.json` |

**Evidence:** `results.json` → `dataset`, `preprocessing`, `e4`, `e5`, `e6`,
`test_usage`; stage notes [`notes/en/e0-setup.md`](../notes/en/e0-setup.md)
through [`notes/en/e7-delivery.md`](../notes/en/e7-delivery.md).

## What the data said

| finding | number | design consequence |
|---|---|---|
| silent time | 96.54% of hours sit in gaps > 60 s; median inter-line gap 0.026 s | event windows, not time windows |
| source dominance | one node 43.7% of alerts; largest storm 152,183 alerts | clusters/patterns risk domination by one source |
| time dominance | June 2005 = 224,979 alerts | chronological split, per-period metrics |
| label vs severity | all alerts are `FATAL`/`FAILURE`, but only 40.7% of `FATAL` lines are alerts | severity is a baseline, not the label |
| vocabulary drift | 3,967 of 4,372 templates appear after day 30; test UNK 68.45% | chronological split plus UNK-free reporting |
| circular pre-alerts | 99.72% of alerts have an earlier alert within 60 s; mean 658 | E6 not viable |

**Evidence:** `results.json` → `eda`; `reports/tables/e1_01..e1_10*.csv`,
`e1_findings.json`; [`notes/en/e1-eda.md`](../notes/en/e1-eda.md).

## E4 - baselines and the sequence model

Validation next-event top-1:

| model | all | UNK-free | changed positions |
|---|---|---|---|
| majority_next | 0.0000 | 0.0000 | 0.0000 |
| repeat_last | 0.8680 | 0.8432 | 0.0000 |
| bigram | 0.8877 | 0.8650 | 0.2644 |
| GRU (epoch 7/15) | 0.8961 | 0.8762 | 0.3678 |
| GRU minus bigram | +0.0084 | +0.0112 | +0.1034 |

The pre-registered +0.02 bar on all positions was not met. The 10.3-point gain
on changed positions is real but was not the registered criterion, so it is a
secondary finding. The GRU run was verified: `best.pt` reloaded in our
environment reproduced identical numbers on our validation data.

**Evidence:** `results.json` → `e4`; `reports/tables/e4_baselines.csv`,
`e4_gru_validation.json`, `e4_summary.csv`; [`notes/en/e4-baselines.md`](../notes/en/e4-baselines.md).

## E5 - clustering

Selected on validation: GRU embeddings, k=15 (silhouette 0.7562 versus
TF-IDF+SVD 0.6413 at k=17). A validation sensitivity check confirms the same
call by tag NMI (0.4826 versus 0.2306).

Test, once:

| aspect | value |
|---|---|
| silhouette / Davies-Bouldin / Calinski-Harabasz | 0.8685 / 1.019 / 9,993 |
| binary NMI / ARI | 0.0337 / -0.0732 |
| tag NMI / ARI (n=2,100) | 0.0731 / 0.0181 |
| shuffled-label sanity | NMI 0.0002 |
| dominant cluster | 68.6% of test windows, 95.1% of test alerts, 97.7% UNK |
| empty clusters on test | 6 of 15 |

Conclusion: the clusters are geometrically clean and not aligned with labels.
Tag NMI falls from 0.4826 (validation) to 0.0731 (test), consistent with the
drift measured in E1. Annex D proves the cause.

**Evidence:** `results.json` → `e5`; `reports/tables/e5_selection.csv`,
`e5_metrics.json`, `e5_coverage.csv`, `e5_cluster_profiles.csv`,
`e5_test_lock.json`; [`notes/en/e5-clustering.md`](../notes/en/e5-clustering.md);
official E5 card in [`scenarios.md`](scenarios.md).

## E6 - pattern mining

Skipped. The E1 viability gate failed (99.72% circular pre-alerts; only 968
storm-start alerts). Reason and evidence:
[`notes/en/e6-patterns.md`](../notes/en/e6-patterns.md).

**Evidence:** `results.json` → `e6`; `reports/tables/e1_04_burstiness.csv`,
`e1_09_prealert_overlap.csv`, `e1_10_pattern_viability.csv`.

## Cluster naming (Annex E)

The Annex E cluster names are a **post-hoc interpretation layer**, not labels.
Procedure: mechanical draft names from the summary hierarchy, then
**LLM-assisted, human-audited** names before commit. No refit, no
re-clustering, official test not re-read, and names were never used for
training, selection, or evaluation. The official map and Scenario D map are
shown separately because k-means cluster IDs are not comparable across runs.
Full details: [`cluster-names.md`](cluster-names.md).

**Evidence:** `results.json` → `exploratory_annex.E_cluster_naming`;
`reports/tables/e_annex_official_cluster_names.csv`,
`e_annex_scenarioD_cluster_names.csv`, `e_annex_e_summary.json`;
[`decisions/MEMO-2026-12-15`](../decisions/MEMO-2026-12-15-cluster-naming.md).

## Appendix - E2 scenario checks (exploratory)

All annexes ran after the pipeline freeze; official test was not re-read by
D/E, and none of these numbers changed the reported configuration. Full
evidence cards and reproduce commands: [`scenarios.md`](scenarios.md).

| ID | scenario | status | key numbers | evidence |
|---|---|---|---|---|
| A / S3 | windows 20/30/60 | validation | ranking stable; bigram 0.8877 at all three; SVD k 19/17/18 | `e7_annex_a_windows.csv`, key `A_window_size` |
| B / S2 | storm node ablation | validation | GRU binary NMI 0.0759 → 0.0814 (cap); storm not the validation carrier | `e7_annex_b_nodes.csv`, key `B_node_stratification` |
| C / S1 | masks off | validation | validation UNK 19.44% → 70.55%; bigram 0.8877 → 0.8359; masking helps | `e7_annex_c_masks.csv`, key `C_masks_off` |
| D / S4 | random split | random D_test | UNK 68.45% → 0.21%; GRU tag NMI 0.0731 → 0.7521 (k=20), 0.7322 (k=15); drift proven | `e7_annex_d_*.csv`, `e7_annex_d_summary.json`, key `D_random_split` |
| E | cluster naming | interpretation | official 6/15 empty, D 0/15; see [`cluster-names.md`](cluster-names.md) | `e_annex_*.csv`, key `E_cluster_naming` |

Summary evidence: `reports/tables/e7_annex_summary.json`,
`e7_annex_d_summary.json`, `reports/results.json` → `exploratory_annex`.
Memo D: [`decisions/MEMO-2026-12-14`](../decisions/MEMO-2026-12-14-scenario-d-random-split-diagnostic.md).
Memo E: [`decisions/MEMO-2026-12-15`](../decisions/MEMO-2026-12-15-cluster-naming.md).

## Limitations

- 68.45% of test events use templates absent from train; without the
  UNK-free view the numbers would look better than reality.
- One node contributes 43.7% of alerts; alert traffic is not independent.
- k selection did not penalize empty clusters; 6 of 15 are empty on test.
- Silhouette is not directly comparable across feature spaces.
- The GRU run used a different environment than the pins (torch 2.11.0+cu128, py3.11.9).
- Precursor chains stay unanswered because E6 was skipped.
- Scenario D is a random pre-test split, not a deployment estimate.

## Reproduction

Full command order lives in [`pipeline.md`](pipeline.md). Raw data is never
committed; see `data/raw/README.md` for the Loghub source and citation.
