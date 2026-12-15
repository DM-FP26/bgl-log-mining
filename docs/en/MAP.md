# Docs map

Documentation entry point for the project's main question: **can BGL log
windows be grouped into meaningful clusters?**
Indonesian version: [`docs/MAP.md`](../MAP.md).

## Authority rules

| Information type | Single source | Do not quote from |
|---|---|---|
| Numbers and metrics | `reports/results.json` (+ tables under `reports/tables/`) | slides, README, manual copies |
| Decisions and pre-registration | `docs/decisions/DECISION-LOG.md` + dated memos | stage notes, report |
| Cluster names | `docs/cluster-names.md` + `e_annex_*` tables | evaluation labels / ground truth |
| Pipeline flow and commands | `docs/pipeline.md` + `scripts/eN_*.py` | verbal memory |
| Evidence for exploratory scenarios | `docs/scenarios.md` + `e7_annex_*` tables | summaries without paths |

## Pick a path

| Who you are | Read in order |
|---|---|
| Presenter (5 minutes) | [`docs/en/README.md`](README.md) → diagram → Streamlit app ([`app/main.py`](../../app/main.py)) / [`docs/en/report.md`](report.md) Question and short answer |
| Grader | [`docs/en/report.md`](report.md) → [`docs/en/scenarios.md`](scenarios.md) cards E5, D, E → [`docs/en/cluster-names.md`](cluster-names.md) |
| Auditor | [`DECISION-LOG.md`](../decisions/DECISION-LOG.md) → memos → stage [`docs/notes/en/`](../notes/en/) → `reports/results.json` |
| Rerun from scratch | [`docs/en/pipeline.md`](pipeline.md) → per-stage commands → `pytest tests/ -q` |
| Looking for one number | `reports/results.json` (also indexed below) |

## Canonical home per topic

| Topic | Document |
|---|---|
| Project landing | [`docs/en/README.md`](README.md) |
| Full clustering answer | [`docs/en/report.md`](report.md) |
| Two named cluster maps + provenance | [`docs/en/cluster-names.md`](cluster-names.md) |
| Evidence cards: official E5 + core D/E + supporting A/B/C | [`docs/en/scenarios.md`](scenarios.md) |
| Pipeline E0-E7 from entry point | [`docs/en/pipeline.md`](pipeline.md) |
| Streamlit presentation dashboard (4 tabs, links to GitHub source) | [`app/main.py`](../../app/main.py) + guide in [`docs/en/pipeline.md`](pipeline.md#presentation-app-streamlit) |
| This docs map | `docs/en/MAP.md` |
| Per-stage evidence notes | [`docs/notes/en/`](../notes/en/) |
| Frozen decisions + memos | [`docs/decisions/`](../decisions/) |
| Original specification | [`docs/V2-SPEC.md`](../V2-SPEC.md) |
| Consolidated numbers | [`reports/results.json`](../../reports/results.json) |

## Official stage evidence index

| Stage | Question | Script | Main artifacts | JSON key in `results.json` | Note |
|---|---|---|---|---|---|
| E0 | Does the dataset match published figures? | `scripts/e0_setup.py` | `reports/tables/e0_dataset_manifest.json` | `dataset`, `environment` | [`notes/en/e0-setup.md`](../notes/en/e0-setup.md) |
| E1 | What did the data say for choosing clustering parameters? | `scripts/e1_eda.py` | `reports/tables/e1_01..e1_10*.csv`, `e1_findings.json`, `reports/figures/e1_*.png` | `eda` | [`notes/en/e1-eda.md`](../notes/en/e1-eda.md) |
| E2 | Which clustering parameters were frozen? | `scripts/e2_decision_support.py` | `reports/tables/e2_split_candidates.csv`, `e2_vocab_coverage.csv` | - | [`notes/en/e2-decisions.md`](../notes/en/e2-decisions.md) |
| E3 | Parser, masks, windows, split | `scripts/e3_preprocess.py` | `reports/tables/e3_manifest.json`, `data/processed/*` | `preprocessing` | [`notes/en/e3-preprocessing.md`](../notes/en/e3-preprocessing.md) |
| E4 | Candidate representations (TF-IDF+SVD, GRU embeddings) + supporting baselines | `scripts/e4_baselines.py`, `scripts/e4_train_gru.py` | `e4_baselines.csv`, `e4_representations.json`, `e4_gru_validation.json`, `e4_summary.csv` | `e4` | [`notes/en/e4-baselines.md`](../notes/en/e4-baselines.md) |
| E5 | **Core question: are clusters meaningful?** Test once | `scripts/e5_cluster.py`, `scripts/e5_sensitivity.py` | `e5_metrics.json`, `e5_selection.csv`, `e5_validation_sensitivity.csv`, `e5_coverage.csv`, `e5_cluster_profiles.csv`, `e5_test_lock.json` | `e5`, `test_usage` | [`notes/en/e5-clustering.md`](../notes/en/e5-clustering.md) |
| E6 | Pattern mining? | - (skipped) | `e1_04`, `e1_09`, `e1_10` | `e6` | [`notes/en/e6-patterns.md`](../notes/en/e6-patterns.md) |
| E7 | Results and annex consolidation | `scripts/e7_results.py` | `reports/results.json`, `reports/tables/e7_annex_*` | everything | [`notes/en/e7-delivery.md`](../notes/en/e7-delivery.md) |

## Scenario evidence index (details in [`scenarios.md`](scenarios.md))

| ID | Role in the answer | Question | Script | Artifacts | JSON key |
|---|---|---|---|---|---|
| Official E5 | **core** | Do clusters align with labels? | `scripts/e5_cluster.py`, `scripts/e5_sensitivity.py` | `e5_*.json/csv`, `e5_test_lock.json` | `e5`, `test_usage` |
| S4 / Annex D | **core** | Is drift why clusters are not meaningful? | `scripts/e7_annex_d_random_split.py` | `e7_annex_d_*.json/csv` | `exploratory_annex.D_random_split` |
| Annex E | **core (interpretation)** | What are the two cluster maps? | `scripts/e7_annex_e_cluster_naming.py` | `e_annex_official_cluster_names.csv`, `e_annex_scenarioD_cluster_names.csv`, `e_annex_e_summary.json` | `exploratory_annex.E_cluster_naming` |
| S1 / Annex C | supporting | Does masking help? | `scripts/e7_annex_scenarios.py` | `e7_annex_c_masks.csv`, `e7_annex_summary.json` | `exploratory_annex.C_masks_off` |
| S2 / Annex B | supporting | Does the storm node carry clustering? | `scripts/e7_annex_scenarios.py` | `e7_annex_b_nodes.csv`, `e7_annex_summary.json` | `exploratory_annex.B_node_stratification` |
| S3 / Annex A | supporting | Does window size change the ranking? | `scripts/e7_annex_scenarios.py` | `e7_annex_a_windows.csv`, `e7_annex_summary.json` | `exploratory_annex.A_window_size` |

Memos: D → [`MEMO-2026-12-14`](../decisions/MEMO-2026-12-14-scenario-d-random-split-diagnostic.md);
E → [`MEMO-2026-12-15`](../decisions/MEMO-2026-12-15-cluster-naming.md).

## Status

Done: E0-E7, annexes A-E, bilingual report, tests (`pytest tests/ -q`),
Streamlit presentation app (`app/`). Not built yet: unified notebook (only the
E1 tour exists at `notebooks/e1_eda_tour.ipynb`).
