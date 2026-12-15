# Scenario evidence cards

Evidence cards for the main question: **can BGL log windows be grouped into
meaningful clusters?** The first three cards are the core answer: official E5
(clustering result), S4/Annex D (cause of drift), and Annex E (interpretation
of the two cluster maps). S1/S2/S3 are supporting checks. All exploratory
scenarios ran after the pipeline freeze; none changed the reported
configuration, and appendices D/E did not re-read the official test split.
Indonesian version: [`docs/scenarios.md`](../scenarios.md). Command flow:
[`pipeline.md`](pipeline.md).

---

## Official E5 (locked, core)

| Field | Content |
|---|---|
| Role | **Core**: answers whether clusters are meaningful. |
| Question | Do 30-event clusters align with alert labels? |
| Status | **Official, frozen.** Test evaluated once (2026-12-13T21:27:52), lock `reports/tables/e5_test_lock.json`. |
| Reproduce | `python scripts/e5_cluster.py` then `python scripts/e5_sensitivity.py` |
| Evidence | `reports/tables/e5_selection.csv`, `e5_validation_sensitivity.csv`, `e5_metrics.json`, `e5_coverage.csv`, `e5_cluster_profiles.csv`, `e5_test_lock.json`; `results.json` → `e5`, `test_usage` |
| Narrative | [`notes/en/e5-clustering.md`](../notes/en/e5-clustering.md), [`report.md`](report.md) Clustering section |
| Key numbers | Validation: GRU embedding k=15 sil 0.7562 vs TF-IDF+SVD k=17 sil 0.6413. Test: silhouette 0.8685; binary NMI 0.0337, tag NMI 0.0731 (bars 0.05 / 0.10 → fails); 6/15 clusters empty; dominant cluster 68.6% of windows, 95.1% of test alerts, 97.7% UNK |
| Do not claim | Clusters do not align with labels; high silhouette is not evidence of meaning; UNK-free tag number (NMI 0.7563, n=239) is only a hint |

## S4 / Annex D - random split (core)

| Field | Content |
|---|---|
| Role | **Core**: proves vocabulary drift as the cause of label misalignment. |
| Question | If the chronological split is replaced by a random split over the same windows, is drift the cause of the negative? |
| What changed | Split only: whole official train+validation windows (134,776) shuffled 70/15/15 → D_train 94,343 / D_val 20,216 / D_test 20,217; model, masking, k procedure same |
| Status | **Exploratory, dated memo 2026-12-14.** Official test not read; vocabulary rebuilt from D_train (1,816 IDs) |
| Reproduce | `python scripts/e7_annex_d_random_split.py` |
| Evidence | `reports/tables/e7_annex_d_summary.json`, `e7_annex_d_splits.csv`, `e7_annex_d_unk.csv`, `e7_annex_d_ksearch.csv`, `e7_annex_d_models.csv`, `e7_annex_d_clusters.csv`; `results.json` → `exploratory_annex.D_random_split`; memo [`decisions/MEMO-2026-12-14`](../decisions/MEMO-2026-12-14-scenario-d-random-split-diagnostic.md) |
| Key numbers | D_test UNK 0.21% vs official test 68.45%; selected GRU k=20: tag NMI 0.7521, binary 0.1489; matched k=15: 0.7322 / 0.1427 vs official 0.0731 / 0.0337; TF-IDF k=16: 0.1741 / 0.1121; 0/15 empty clusters |
| Conclusion | Vocabulary drift is demonstrated as the main cause; representations were never broken, the future was. |
| Do not claim | D_test is a random pre-test split, not a deployment estimate; does not override E5; binary alignment stays weak (0.14) even without drift |

## Annex E - post-hoc cluster naming (core interpretation)

| Field | Content |
|---|---|
| Role | **Core (interpretation)**: reads what the two already-computed cluster maps contain. |
| Question | Descriptive names for the official and Scenario D cluster maps |
| Status | **Exploratory, interpretation layer.** No refit, no re-clustering, official test not re-read, no new metric |
| Reproduce | `python scripts/e7_annex_e_cluster_naming.py` |
| Evidence | `reports/tables/e_annex_official_cluster_names.csv`, `e_annex_scenarioD_cluster_names.csv`, `e_annex_e_summary.json`; `results.json` → `exploratory_annex.E_cluster_naming`; memo [`decisions/MEMO-2026-12-15`](../decisions/MEMO-2026-12-15-cluster-naming.md) |
| Provenance | Mechanical draft from the summary hierarchy; names **LLM-assisted, human-audited** before commit |
| Key numbers | Official: 6/15 empty (Ghost Neighborhood), largest cluster 68.6% of windows, 97.7% UNK. D: 0/15 empty, largest 42.9%, max UNK 3.7%, 2 clusters >60% alert (92.3% and 95.8%) |
| Details | [`cluster-names.md`](cluster-names.md) |

**Never call cluster names ground truth or evaluation labels.** They are
post-hoc descriptions; official and D cluster IDs are not comparable.

## S1 / Annex C - masks off (supporting)

| Field | Content |
|---|---|
| Role | Supporting: checks whether masking helps the clustering representation. |
| Question | Does masking help or hide signal? |
| What changed | Exact messages instead of masked templates; same vocab rule, window size, and recipes |
| Status | **Exploratory, pre-registered scenario C in DECISION-LOG.** Validation only. |
| Reproduce | `python scripts/e7_annex_scenarios.py` |
| Evidence | `reports/tables/e7_annex_c_masks.csv`, `e7_annex_summary.json`; `results.json` → `exploratory_annex.C_masks_off` |
| Key numbers | Vocab 65,319 vs 921; validation UNK 70.55% vs 19.44%; bigram top-1 0.8359 vs 0.8877; bigram UNK-free 0.5218 vs 0.8650; SVD k=7 sil 0.7634 vs k=17 sil 0.6413; validation binary NMI 0.0000 vs 0.0845 |
| Conclusion | Masking helps generalisation. |
| Do not claim | Higher silhouette for exact messages is not evidence of a better representation (not comparable across feature spaces) |

## S2 / Annex B - node ablation (supporting)

| Field | Content |
|---|---|
| Role | Supporting: checks whether clustering is carried by one storm node. |
| Question | Does one storm node carry clustering? |
| What changed | The 43.7%-alert node `R30-M0-N9-C:J16-U01` removed from or capped inside the clustering fit; evaluated on full validation |
| Status | **Exploratory, pre-registered scenario B in DECISION-LOG.** Validation only. |
| Reproduce | `python scripts/e7_annex_scenarios.py` |
| Evidence | `reports/tables/e7_annex_b_nodes.csv`, `e7_annex_summary.json`; `results.json` → `exploratory_annex.B_node_stratification` |
| Key numbers | GRU k=15 validation binary NMI: full 0.0759, drop 0.0778, cap 0.0814 (tag NMI 0.4826 → 0.5014 → 0.5617). TF-IDF k=17: full 0.0845, drop 0.0912, cap 0.1065. Storm node dominates 0 validation windows |
| Conclusion | On validation, clustering is not carried by the storm. |
| Do not claim | Test was not re-read; the 95.1% test-alert dominance in the dominant cluster remains a declared limitation, neither proven nor disproven here |

## S3 / Annex A - window size 20/30/60 (supporting)

| Field | Content |
|---|---|
| Role | Supporting: checks window-size sensitivity. |
| Question | Does window size change baseline ranking? |
| What changed | Window size 20 / 30 / 60 events; baselines + TF-IDF/SVD (GRU not retrained) |
| Status | **Exploratory, pre-registered scenario A in DECISION-LOG.** Validation only. |
| Reproduce | `python scripts/e7_annex_scenarios.py` |
| Evidence | `reports/tables/e7_annex_a_windows.csv`, `e7_annex_summary.json`; `results.json` → `exploratory_annex.A_window_size` |
| Key numbers | Val windows 36,125 / 24,083 / 12,041; bigram top-1 0.8877 at all three; ranking bigram > repeat-last > majority stable; SVD best k 19 / 17 / 18, silhouette 0.6938 / 0.6413 / 0.6881 |
| Conclusion | 30 is not a knife-edge choice; the size-30 row reproduces locked numbers exactly. |
| Do not claim | GRU was not retested; not evidence of optimal size outside this range |
