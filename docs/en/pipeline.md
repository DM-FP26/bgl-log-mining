# Pipeline from entry point

Full E0 to E7 flow for the main question: **can BGL log windows be grouped
into meaningful clusters?** Scripts, commands, inputs, outputs, and evidence.
Numbers live in `reports/results.json`; docs map in [`MAP.md`](MAP.md).
Indonesian version: [`docs/pipeline.md`](../pipeline.md).

## Data flow

`data/raw/BGL.log` → parser + mask + template (E3) → `data/processed/windows_X.npy`
and `windows_meta.parquet` (158,263 x 30) → chronological 70/15/15 split →
E4 candidate representations (TF-IDF+SVD, GRU embeddings) + supporting
baselines → E5 clustering (k 2..20, selected on validation) → test once →
E7 `reports/results.json` + two named cluster maps (Annex E). The Annex D
drift diagnostic runs after the freeze and is core to the answer; A/B/C are
supporting checks. No annex changed the reported configuration.

## Stage by stage

| Stage | Input | Script / command | Output | Evidence | Status |
|---|---|---|---|---|---|
| E0 | `data/raw/BGL.log`, `configs/base.toml` | `scripts/e0_setup.py --force` | `reports/tables/e0_dataset_manifest.json` | `reports/results.json` → `dataset`, `environment` | gate passed, 0% difference |
| E1 | `data/raw/BGL.log` | `scripts/e1_eda.py prep --force` then `scripts/e1_eda.py analyse` (or `all --force`) | `data/interim/e1_*`, `reports/tables/e1_01..e1_10*.csv`, `e1_templates.csv`, `e1_findings.json`, `reports/figures/e1_*.png` | `results.json` → `eda`; [`notes/en/e1-eda.md`](../notes/en/e1-eda.md) | 10 analyses done |
| E2 | E1 tables | `scripts/e2_decision_support.py` | `reports/tables/e2_split_candidates.csv`, `e2_vocab_coverage.csv`; [`decisions/DECISION-LOG.md`](../decisions/DECISION-LOG.md) frozen 2026-12-09 | 15 locked rows + pre-registration | locked, changes via dated memo only |
| E3 | E2 table + raw log | `scripts/e3_preprocess.py --force` | `data/processed/windows_X.npy`, `windows_meta.parquet`, `vocab.json`; `reports/tables/e3_manifest.json` | `results.json` → `preprocessing`; [`notes/en/e3-preprocessing.md`](../notes/en/e3-preprocessing.md) | 158,263 windows, 921 vocab IDs |
| E4 | `windows_X.npy`, `windows_meta.parquet` | `scripts/e4_baselines.py --force`; `scripts/e4_train_gru.py --device cuda --epochs 15` | `e4_baselines.csv`, `e4_representations.json`, `e4_gru_validation.json`, `e4_summary.csv`, `e4_gru_history.csv`; `artifacts/runs/e4_20261210_201742/` | `results.json` → `e4`; [`notes/en/e4-baselines.md`](../notes/en/e4-baselines.md) | representations + supporting baselines |
| E5 | E4 representations | `scripts/e5_cluster.py`; `scripts/e5_sensitivity.py` | `e5_selection.csv`, `e5_validation_sensitivity.csv`, `e5_metrics.json`, `e5_coverage.csv`, `e5_cluster_profiles.csv`, `e5_test_lock.json` | `results.json` → `e5`, `test_usage`; [`notes/en/e5-clustering.md`](../notes/en/e5-clustering.md) | **core question**; test once, misses NMI bars |
| E6 | E1 viability gate | - (skipped) | `e1_04`, `e1_09`, `e1_10` as decision evidence | `results.json` → `e6`; [`notes/en/e6-patterns.md`](../notes/en/e6-patterns.md) | skipped by E2 |
| E7 | all stage tables | `scripts/e7_results.py --force` | `reports/results.json` (schema v3) | all `results.json` keys; [`notes/en/e7-delivery.md`](../notes/en/e7-delivery.md) | single source of numbers |

## Annexes: core answer and supporting checks

| ID | Role | Command | Evidence | Card |
|---|---|---|---|---|
| D / S4 | **core**: drift diagnostic (random split) | `scripts/e7_annex_d_random_split.py` | `e7_annex_d_summary.json`, `e7_annex_d_*.csv`, key `exploratory_annex.D_random_split` | [`scenarios.md`](scenarios.md) |
| E / names | **core**: interpret the two cluster maps | `scripts/e7_annex_e_cluster_naming.py` | `e_annex_official_cluster_names.csv`, `e_annex_scenarioD_cluster_names.csv`, `e_annex_e_summary.json`, key `exploratory_annex.E_cluster_naming` | [`cluster-names.md`](cluster-names.md) |
| A / S3 | supporting: window size 20/30/60 | `scripts/e7_annex_scenarios.py` | `e7_annex_a_windows.csv`, `e7_annex_summary.json`, key `exploratory_annex.A_window_size` | [`scenarios.md`](scenarios.md) |
| B / S2 | supporting: storm node ablation | `scripts/e7_annex_scenarios.py` | `e7_annex_b_nodes.csv`, `e7_annex_summary.json`, key `exploratory_annex.B_node_stratification` | [`scenarios.md`](scenarios.md) |
| C / S1 | supporting: masks off | `scripts/e7_annex_scenarios.py` | `e7_annex_c_masks.csv`, `e7_annex_summary.json`, key `exploratory_annex.C_masks_off` | [`scenarios.md`](scenarios.md) |

## Presentation app (Streamlit)

Read-only dashboard in `app/` for presenting and Q&A. It does not recompute
metrics: all numbers are read from `reports/results.json`,
`reports/tables/`, and `reports/figures/`; vocabulary is read from
`data/processed/vocab.json`, falling back to `vocab_sample.json` and then the
920 templates in `e1_templates.csv`.

From a fresh clone: make sure you are on branch `eda-driven` (`git checkout
eda-driven`) and install the app dependencies (`pip install streamlit plotly
pandas`).

```bash
source .venv/bin/activate
streamlit run app/main.py
```

| Tab | Contents |
|---|---|
| Overview | Verdict card, official test key stats, E4 summary |
| Clusters | Side-by-side official vs Scenario D cluster maps (`e_annex_*_cluster_names.csv`) |
| Live Parser | Log-line sandbox: `parse_line` → masking/template → vocab ID or UNK |
| Checks | Sub-tabs: Drift Proof, Robustness, Models, Charts, Rules |

Underlined key terms link directly to exact files and line ranges on GitHub
(`app/code_refs.py`); the repo/branch base comes from remote `origin` and HEAD,
overridable with `GITHUB_REPO_URL` and `GITHUB_BRANCH`.

## Reproduction order

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# place BGL.log in data/raw/ (source: Loghub, see data/raw/README.md)

python scripts/e0_setup.py --force
python scripts/e1_eda.py all --force
python scripts/e2_decision_support.py
python scripts/e3_preprocess.py --force
python scripts/e4_baselines.py --force
python scripts/e4_train_gru.py --device cuda --epochs 15
python scripts/e5_cluster.py
python scripts/e5_sensitivity.py
python scripts/e7_annex_scenarios.py
python scripts/e7_annex_d_random_split.py
python scripts/e7_annex_e_cluster_naming.py
python scripts/e7_results.py --force
python -m pytest tests/ -q
```

Note: the E4 GRU run used a teammate's GPU (environment recorded in the E4
note); `--sample` paths only check plumbing and are never results. E1 evidence
tour: `notebooks/e1_eda_tour.ipynb`.
