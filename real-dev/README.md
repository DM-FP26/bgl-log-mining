# real-dev: BGL log mining, the readable version

This folder is the same project as one directory up, rebuilt small enough to read in one
sitting. Stages 0 and 1 (setup, download, parsing, the dirty-data audit and the eight EDA
figures) are real code here, about 200 lines of plain Python in `analyze.py`. Stages 2 to 6
are explained in `walkthrough.ipynb` and in the table below, with pointers to the committed
artifacts the full repo already produced. Nothing in this folder imports `bgllog`; nothing
here is a second implementation of a later stage.

## The data in five sentences

The Blue Gene/L (BGL) supercomputer at Lawrence Livermore ran from 2004 to 2008 and its
event logs are published by Loghub. The file is 4,747,963 lines from 2005.06.03 to 2006.01.04,
one log record per line, 709 MB uncompressed. The first column is the label: a literal `-`
means a normal line, any other token (`KERNDTLB`, `APPSEV`, ...) is an alert tag. 7.34% of
lines are alerts, and the task is to cluster event sequences and mine frequent patterns that
precede alerts, not to predict them.

## Pipeline

```
stage 0  setup + config (seed 42, paths, thresholds)               [code in this folder]
stage 1  download -> parse -> audit -> 8 EDA figures               [code in this folder]
stage 2  templates (masking + Drain3) -> windows -> split -> vocab [read-only: artifacts/]
stage 3  association rules + sequential patterns, pre-alert vs control
stage 4  LSTM / GRU next-event models, bigram + repeat-last baselines
stage 5  train on the GPU box (RTX 5060), pull metrics back       [read-only: handoff/]
stage 6  cluster the learned embeddings, k selection, NMI/ARI
stage 7  evaluation: anomaly score, alert coverage, mixed clusters
stage 8  Streamlit demo                                            [read-only: app/]
stage 9  report draft + defense pack
```

## Stage by stage

| Stage | What was done | Where to look |
|---|---|---|
| 0 | environment, config file, seed, path helpers | `scripts/`, `src/bgllog/` |
| 1 | parse every line, audit the mess, eight EDA figures | `reports/figures/eda_*.png`, `reports/tables/dirty_data_audit.csv`, `reports/tables/alert_tags.csv` |
| 2 | 396 templates, windows of 20/step 10, chronological split, train-only vocab | `data/processed/templates.csv`, `artifacts/vocab.json`, `handoff/windows.npz` |
| 3 | association rules (support/confidence/lift) and sequential patterns | `artifacts/patterns/rules.csv`, `reports/tables/sequential_patterns_prealert.csv` |
| 4 | next-event models and baselines | `configs/train.yaml`, `src/bgllog/models.py` |
| 5 | GPU training results | `handoff/results/lstm/metrics.json`, `reports/tables/dl_model_comparison.csv` |
| 6 | clustering of four representations | `artifacts/clusters/cluster_profiles.json`, `reports/tables/clustering_metrics.csv` |
| 7 | anomaly score, coverage, error analysis | `reports/tables/eval_anomaly_score.csv`, `reports/figures/eval_overview.png` |
| 8 | Streamlit demo | `app/streamlit_app.py`, `artifacts/demo_samples.json` |
| 9 | Indonesian report draft and defense pack | `reports/laporan-draft.md`, `docs/defense-pack-id.md` |

## Run it

```bash
cd real-dev
python -m venv .venv && .venv/bin/pip install -r requirements.txt
python analyze.py            # full log, about a minute, writes figures/ and out/
python analyze.py --sample   # 200k lines, about 5 seconds, writes figures/sample/ and out/sample/
```

PowerShell:

```powershell
cd real-dev
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python analyze.py
python analyze.py --sample
```

The sample run writes only into `figures/sample/` and `out/sample/`, so it can never
overwrite the full-run figures and `out/summary.json` that are committed here.

`analyze.py` looks for `real-dev/data/BGL.log` first, then `../data/raw/BGL.log` (the full
repo already has it), and only downloads the 57 MB zip when neither exists. A full run also
prints a `this run / reports/results.json` table and exits 3 if any row disagrees.

## What each figure says

- `eda_alert_ratio.png`: 348,460 of 4,747,963 lines are alerts, 7.34%.
- `eda_alert_tags.png`: a handful of KERN* tags dominate; many tags are rare.
- `eda_lines_per_day.png`: volume is stable per day, alert lines are a thin red cap on top.
- `eda_alert_bursts.png`: alerts arrive in dense bursts with silent days between them.
- `eda_level_by_alert.png`: most lines are INFO/DEBUG; FATAL is not the same as alert.
- `eda_component.png`: a few components produce almost all lines, with very different alert rates.
- `eda_top_nodes.png`: a few nodes log constantly; the highest alert rates belong to other nodes.
- `eda_msg_length.png`: message lengths are right-skewed, median 26 characters, max 838.

## Six numbers you should be able to say out loud

1. **4,747,963 lines, 348,460 alerts, 7.34%** (`out/summary.json`).
2. **396 templates** from 358,360 unique messages (`../reports/results.json` -> `preprocessing.n_templates`).
3. **474,795 windows** of 20 lines with step 10 (`../reports/results.json` -> `preprocessing.n_windows`).
4. **60.5% of test tokens are UNK** (`../reports/results.json` -> `preprocessing.per_split.test.unk_ratio`).
5. **Next-event top-1: LSTM 95.8%, GRU 96.0%, bigram 96.3%** on all test windows, but on
   UNK-free windows LSTM 96.0% beats bigram 95.4% (`dl.lstm.test`, `dl.gru.test`, `dl.baselines`).
6. **K-Means on LSTM embeddings: alert-tag NMI 0.096** (`clustering_summary.metrics`, representation `lstm`).

## Three things that surprised us

- **FATAL is not alert.** 855,501 lines carry level FATAL and 507,103 of them are not alerts;
  the label column and the level column are independent.
- **The test period is concept drift.** The vocabulary is built from the training months only,
  so 60.5% of test tokens are UNK: the machine simply logs different messages by late 2005.
- **The simple bigram is hard to beat.** It wins top-1 on all test windows (96.3% vs 96.0% GRU)
  because most next events just repeat the last one, but on UNK-free positions where the next
  event actually changes it drops to 30.1% while the LSTM reaches 45.0%.

## What this folder does not claim

It is not an independent reimplementation of stages 2 to 6. Those numbers are read from
`../reports/results.json` and never retyped. If the full pipeline is re-run and `results.json`
changes, the notebook numbers change with it; the stage-0/1 code here is the only thing this
folder recomputes from raw data.
