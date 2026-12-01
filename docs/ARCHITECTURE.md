# Architecture

Scope: stages S00 to S06 plus the S10 deck. S07 to S09 are specs only (`docs/stages/`).

Thin CLIs in `scripts/` drive the package in `src/bgllog/`. Every number lands in `reports/results.json`.

## Layers

| Layer | Where | Job |
|---|---|---|
| Entry points | `scripts/s01` to `s06`, `s10`, `train.py` | args, figures, writing reports |
| Library | `src/bgllog/` | the testable logic, about 900 lines |
| Config | `configs/default.yaml` | every tunable, seed 42 |
| Data | `data/` | raw and interim never committed |
| Artifacts | `artifacts/`, `handoff/` | models, cluster models, vocab, Drain3 state |
| Outputs | `reports/` | `results.json`, figures, tables, deck |

## Flow

```mermaid
flowchart LR
  raw[BGL.log] --> s01[s01 parse + EDA]
  s01 --> pq[parquet]
  pq --> s02[s02 Drain3 + windows]
  pq --> s03[s03 patterns]
  s02 --> win[windows.npz]
  win --> s03
  win --> gpu[GPU training] --> s05[s05 embeddings]
  s05 --> s06[s06 clustering]
  s01 & s02 & s03 & s05 & s06 --> rj[results.json]
  rj --> deck[s10 deck]
```

## Stage map

| Stage | Script | Modules | Writes |
|---|---|---|---|
| S01 | `s01_download_and_eda.py` | `parsing`, `io` | parquet, `eda_*` figures, `dataset`, `dirty_data` |
| S02 | `s02_preprocess.py` | `parsing`, `windows` | templates, vocab, `windows.npz`, `preprocessing` |
| S03 | `s03_patterns.py` | `patterns` | rules, sequences, `pat_*` figures, `patterns` |
| S04 | `s04_make_handoff.py`, `train.py` | `train`, `models` | hand-off package |
| S05 | `s05_extract_embeddings.py` | `embed`, `models` | embeddings, `dl`, `dl_*` figures |
| S06 | `s06_cluster.py` | `clustering`, `embed` | cluster models, `clu_*` figures, `clustering` |
| S10 | `s10_build_slides.py` | reads `reports/` | `reports/slides/progress-fp.pptx` |

## Modules

| Module | Job | Entry points |
|---|---|---|
| `io.py` | config, paths, logging, seed | `load_config`, `get_path`, `ensure_dirs`, `set_seed` |
| `parsing.py` | line to record, masks, Drain3, event ids | `parse_line`, `read_bgl`, `assign_event_ids` |
| `windows.py` | windows, chronological split, vocab | `build_windows`, `chronological_split`, `apply_vocab` |
| `patterns.py` | bursts, controls, FP-Growth, PrefixSpan, checks | `build_prealert`, `build_control`, `mine_rules`, `mine_sequences` |
| `models.py` | LSTM/GRU next-event model | `LogRNN`, `build_model` |
| `train.py` | loop, checkpoints, per-token eval | `load_windows`, `evaluate`, `unk_free_mask` |
| `embed.py` | window embeddings | `embed_windows` |
| `clustering.py` | K-Means sweep, HDBSCAN, metrics | `fit_kmeans`, `choose_k`, `external_metrics` |
| `schema.py` | `results.json` contract | `check_results_schema` |

## results.json

One section per stage, nobody overwrites another's: `env` (S00), `dataset` + `dirty_data` (S01), `preprocessing` (S02), `patterns` (S03), `dl` (S05), `clustering` + `clustering_summary` + `sanity` (S06).

A number that is not in `results.json` or `reports/tables/*.csv` does not go in a note or the deck. `tests/test_results_schema.py` enforces the keys.

## Invariants

- 70/15/15 chronological split with two dropped gap windows. Break it and every metric lies.
- Vocabulary counted on the train split only. Test has 60,5% UNK tokens (concept drift), so metrics are reported for all windows and for the UNK-free subset.
- Windows are 20 events, stride 10.
- Labels are never model input. `s03` adds a time-matched control, temporal hold-out, seed stability and a shuffled-label check.
- Cluster seeds 42, 43, 44; config seed 42 everywhere.

## Where to look

| Question | File |
|---|---|
| Project definition | `docs/00-overview.md` |
| Requirement coverage | `docs/01-requirements-traceability.md` |
| Number definitions | `docs/03-conventions-and-contracts.md` |
| What a stage did | `docs/notes/Sxx-*.md`, `docs/notes/en/Sxx-*.md` |
| Current state | `docs/PROGRESS.md` |
| Figure to report section | `reports/FIGURES-INDEX.md` |
| GPU setup | `docs/GPU-HANDOFF-FRIEND.md` |
| Rebuild commands | `README.md` |
