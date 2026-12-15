# Report - BGL supercomputer log clustering (EDA-driven rebuild)

Single source of numbers: [`reports/results.json`](../../reports/results.json).
Docs map: [`MAP.md`](MAP.md). Pipeline flow: [`pipeline.md`](pipeline.md).
Scenario evidence cards: [`scenarios.md`](scenarios.md). Cluster naming:
[`cluster-names.md`](cluster-names.md). Decisions:
[`decisions/DECISION-LOG.md`](../decisions/DECISION-LOG.md). Indonesian
version: [`docs/report.md`](../report.md).

## Question and short answer

**Main question: can supercomputer log windows from BGL be grouped into
meaningful clusters?**

Short answer: **geometrically yes, semantically not on the chronological
test.** Clusters form cleanly by internal metrics but do not align with alert
labels. The cause is vocabulary drift: most test events use templates train
never saw. Remove the drift with a random split over official
train+validation windows only (Annex D), and meaningful cluster structure
appears.

| aspect | result |
|---|---|
| cluster geometry (test) | silhouette 0.8685, Davies-Bouldin 1.019, Calinski-Harabasz 9,993 |
| binary label (test) | NMI 0.0337, ARI -0.0732 (NMI bar 0.05 → **fails**) |
| 41 tags (test, n=2,100) | NMI 0.0731, ARI 0.0181 (NMI bar 0.10 → **fails**) |
| shuffled-label check | NMI 0.0002 |
| cluster shape | 6 of 15 empty; dominant cluster holds 68.6% of test windows, 95.1% of test alerts, 97.7% UNK |
| test evaluations | 1 (2026-12-13T21:27:52), lock `reports/tables/e5_test_lock.json` |
| cause | 68.45% of test events UNK; Annex D: UNK 0.21%, tag NMI 0.7521 (k=20) / 0.7322 (k=15) |

**Evidence:** `results.json` → `e5`, `test_usage`, `exploratory_annex`;
[`notes/en/e5-clustering.md`](../notes/en/e5-clustering.md); official E5 and
Annex D/E cards in [`scenarios.md`](scenarios.md).

## Data, decisions, and windows (E0-E3)

BGL log (Loghub): 4,747,963 lines, 348,460 alerts (7.34%), 41 tags, 215 days.
Published figures match (0.0000% difference). EDA drove the E2 decisions
frozen on 2026-12-09; E3 implemented them with no extra parameters.

| finding | number | design consequence |
|---|---|---|
| silent time | 96.54% of hours sit in gaps > 60 s; median inter-line gap 0.026 s | event windows, not time windows |
| source dominance | one node 43.7% of alerts; largest storm 152,183 alerts | clusters risk domination by one source |
| time dominance | June 2005 = 224,979 alerts | chronological split, per-period metrics |
| label vs severity | only 40.7% of `FATAL` lines are alerts; 62 alerts are `FAILURE` | label is the line tag, not severity |
| vocabulary drift | 3,967 of 4,372 templates appear after day 30 | chronological split + UNK-free view |
| circular pre-alerts | 99.72% of alerts have an earlier alert within 60 s | E6 pattern mining not viable |

E3 output: 158,263 windows of 30 events, chronological 70/15/15 split
(110,693 / 24,083 / 23,487 windows; 3,320,804 / 722,517 / 704,632 events),
vocab 921 IDs (920 templates + 1 UNK), validation UNK 19.44%, test UNK 68.45%.
Pre-registered bars: binary NMI ≥ 0.05 and tag NMI ≥ 0.10; test touched once.

**Evidence:** `results.json` → `dataset`, `eda`, `preprocessing`;
`reports/tables/e0_dataset_manifest.json`, `e1_01..e1_10*.csv`,
`e1_findings.json`, `e3_manifest.json`; notes
[`notes/en/e0-setup.md`](../notes/en/e0-setup.md) through
[`notes/en/e3-preprocessing.md`](../notes/en/e3-preprocessing.md).

## Representations for clustering (E4, supporting)

E4 provides two candidate representations for clustering: **TF-IDF+SVD(64)**
and **GRU embeddings**. As a supporting check, E4 also evaluated next-event
prediction to see how far a sequence model beats cheap baselines.

| model | all positions | UNK-free | changed positions |
|---|---|---|---|
| majority_next | 0.0000 | 0.0000 | 0.0000 |
| repeat_last | 0.8680 | 0.8432 | 0.0000 |
| bigram | 0.8877 | 0.8650 | 0.2644 |
| GRU (epoch 7/15) | 0.8961 | 0.8762 | 0.3678 |
| GRU minus bigram | +0.0084 | +0.0112 | +0.1034 |

On the prediction criterion, the +0.02 bar is missed (+0.84 points), so the
GRU is not crowned a prediction model; the 10.3-point gain on changed
positions is a secondary finding. That miss is not a ban on its embeddings:
E2 registered TF-IDF+SVD and GRU embeddings as clustering representation
candidates, and E5 chose between them on validation.

**Evidence:** `results.json` → `e4`; `reports/tables/e4_baselines.csv`,
`e4_representations.json`, `e4_gru_validation.json`, `e4_summary.csv`;
[`notes/en/e4-baselines.md`](../notes/en/e4-baselines.md).

## Clustering: selection and test results (E5, core)

Validation selection: scaler and KMeans fitted on a 200,000-window train
sample (seed 42); k tried over 2..20 by validation silhouette; representation
also chosen by validation silhouette.

| representation | k | validation silhouette | populated clusters |
|---|---:|---:|---:|
| TF-IDF + SVD(64) | 17 | 0.6413 | 7 |
| **GRU embeddings** | **15** | **0.7562** | 9 |

Selected: **GRU embeddings, k=15**. Validation sensitivity (test untouched) is
consistent: tag NMI 0.4826 (GRU) vs 0.2306 (TF-IDF); binary NMI 0.0759 vs
0.0845.

Test, once:

| aspect | value |
|---|---|
| silhouette / Davies-Bouldin / Calinski-Harabasz | 0.8685 / 1.019 / 9,993 |
| binary NMI / ARI | 0.0337 / -0.0732 |
| tag NMI / ARI (n=2,100) | 0.0731 / 0.0181 |
| shuffled-label sanity | NMI 0.0002 |
| dominant cluster | 68.6% of test windows, 95.1% of test alerts, 97.7% UNK |
| empty clusters on test | 6 of 15 |

Conclusion: clusters are geometrically clean but not aligned with labels. Tag
NMI falls from 0.4826 (validation) to 0.0731 (test).

UNK-free test view (hint, not main claim): binary NMI 0.1313, ARI 0.0568 on
6,306 windows; tag NMI 0.7563, ARI 0.9096 on only 239 windows, too small for
the main claim.

**Evidence:** `results.json` → `e5`; `reports/tables/e5_selection.csv`,
`e5_validation_sensitivity.csv`, `e5_metrics.json`, `e5_coverage.csv`,
`e5_cluster_profiles.csv`, `e5_test_lock.json`;
[`notes/en/e5-clustering.md`](../notes/en/e5-clustering.md); official E5 card
in [`scenarios.md`](scenarios.md).

## Why it fails: vocabulary drift (Annex D)

Annex D is the core diagnostic for the clustering question. Whole windows from
official train+validation (134,776) were shuffled 70/15/15 (D_train 94,343 /
D_val 20,216 / D_test 20,217); model, masking, and k procedure are identical;
official test was not re-read; vocabulary was rebuilt from D_train only
(1,816 IDs).

| measure | official E5 (chronological test) | Scenario D (random D_test) |
|---|---:|---:|
| event UNK share | 68.45% | 0.21% |
| GRU tag NMI (matched k=15) | 0.0731 | 0.7322 |
| GRU binary NMI (k=15) | 0.0337 | 0.1427 |
| TF-IDF+SVD tag NMI | not evaluated on test | 0.1741 (k=16) |
| empty clusters | 6 of 15 | 0 of 15 |

At D's selected k=20, the GRU reaches tag NMI 0.7521 and binary NMI 0.1489.
The representations were never broken: with shared vocabulary the same
machinery finds clear structure (DTLB Alert Storm 92.3% alert windows,
Storage Alert Cluster 95.8%). Caveats: D is a random pre-test split, not a
production estimate, does not override E5, and binary alignment stays weak
(0.14) even without drift.

**Evidence:** `results.json` → `exploratory_annex.D_random_split`;
`reports/tables/e7_annex_d_summary.json`, `e7_annex_d_*.csv`; memo
[`decisions/MEMO-2026-12-14`](../decisions/MEMO-2026-12-14-scenario-d-random-split-diagnostic.md);
S4 card in [`scenarios.md`](scenarios.md).

## Interpretation: two named cluster maps (Annex E)

The two cluster maps are the main interpretable output of this project: one
for the official map (E5 test, k=15) and one for the Scenario D map (D_test,
k=15).

| measure | official (chronological) | Scenario D (shuffled) |
|---|---:|---:|
| empty clusters | 6 of 15 (Ghost Neighborhood) | 0 of 15 |
| largest cluster | 68.6% of windows (The Drift Blob) | 42.9% of windows |
| max cluster UNK share | 97.7% | 3.7% |
| clusters above 60% alert windows | 0 | 2 (92.3% and 95.8%) |

These names are a **post-hoc interpretation layer**, not labels: mechanical
draft names from the summary hierarchy, then **LLM-assisted names,
human-audited** before commit. No refit, no re-clustering, official test not
re-read, and names were never used for training/selection/evaluation. The
official and D maps are shown separately because k-means cluster IDs are not
comparable across runs. Full tables and per-cluster rationale:
[`cluster-names.md`](cluster-names.md).

**Evidence:** `results.json` → `exploratory_annex.E_cluster_naming`;
`reports/tables/e_annex_official_cluster_names.csv`,
`e_annex_scenarioD_cluster_names.csv`, `e_annex_e_summary.json`; memo
[`decisions/MEMO-2026-12-15`](../decisions/MEMO-2026-12-15-cluster-naming.md).

## Supporting exploratory checks (Annex A/B/C)

Full evidence cards and reproduce commands: [`scenarios.md`](scenarios.md).

| ID | check | status | key numbers | evidence |
|---|---|---|---|---|
| A / S3 | windows 20/30/60 | validation | baseline ranking stable; bigram 0.8877 at all three; SVD k 19/17/18 | `e7_annex_a_windows.csv`, key `A_window_size` |
| B / S2 | storm node ablation | validation | GRU binary NMI 0.0759 → 0.0814 (cap); storm not the validation carrier | `e7_annex_b_nodes.csv`, key `B_node_stratification` |
| C / S1 | masks off | validation | validation UNK 19.44% → 70.55%; bigram 0.8877 → 0.8359; masking helps | `e7_annex_c_masks.csv`, key `C_masks_off` |

Summary evidence: `reports/tables/e7_annex_summary.json`,
`reports/results.json` → `exploratory_annex`.

## E6 - pattern mining

Skipped before test was touched because the E1 viability gate failed (99.72%
circular pre-alerts; only 968 storm-start alerts). Reason and evidence:
[`notes/en/e6-patterns.md`](../notes/en/e6-patterns.md). Precursor-pattern
questions stay unanswered and are recorded as a limitation.

**Evidence:** `results.json` → `e6`; `reports/tables/e1_04_burstiness.csv`,
`e1_09_prealert_overlap.csv`, `e1_10_pattern_viability.csv`.

## Limitations

- 68.45% of test events use templates absent from train; without the UNK-free
  view the numbers would look better than reality.
- One node contributes 43.7% of alerts; alert traffic is not independent.
- k selection did not penalize empty clusters; 6 of 15 are empty on test.
- Silhouette is not directly comparable across feature spaces.
- The GRU run used a different environment than the pins (torch 2.11.0+cu128, py3.11.9).
- Scenario D is a random pre-test split, not a production estimate.
- Precursor chains stay unanswered because E6 was skipped.

## Reproduction

Full command order lives in [`pipeline.md`](pipeline.md). Raw data is never
committed; see `data/raw/README.md` for the Loghub source and citation.
