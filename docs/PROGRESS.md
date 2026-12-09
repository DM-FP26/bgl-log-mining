# PROGRESS

Updated at the end of every stage. Status values: `todo`, `in progress`, `waiting`, `blocked`, `done`, `plan`.

| Stage | Name | Status | Date finished | Key artifacts | Notes / blockers |
|---|---|---|---|---|---|
| S00 | Setup and scaffolding | done | 2026-11-25 | `pyproject.toml`, `src/bgllog/io.py`, `configs/`, `requirements.lock.txt`, `docs/notes/S00-setup.md` | 20 tests pass; repo public in DM-FP26 |
| S01 | Data acquisition + EDA | done | 2026-11-25 | `scripts/s01_download_and_eda.py`, `src/bgllog/parsing.py`, `reports/tables/*`, `reports/figures/eda_*.png`, `docs/notes/S01-data-and-eda.md` | 27 tests pass; counts match published figures exactly |
| S02 | Preprocessing | done | 2026-11-25 | `scripts/s02_preprocess.py`, `src/bgllog/windows.py`, `data/processed/templates.csv`, `artifacts/drain3_state.bin`, `artifacts/vocab.json`, `handoff/windows.npz`, notes (ID + EN) | 396 templates, 474,795 windows; test split has 60.5% UNK tokens (concept drift), see decisions |
| S03 | Pattern mining | done | 2026-11-25 | `scripts/s03_patterns.py`, `src/bgllog/patterns.py`, `reports/tables/{frequent_itemsets,association_rules,sequential_patterns_prealert,pattern_examples}.csv`, `artifacts/patterns/*`, `reports/figures/pat_*.png`, notes (ID + EN) | 606 P + 606 C windows, 83 rules, 293 sequences; 4 honesty checks pass; low recall |
| S04 | Training code + handoff package | done | 2026-11-25 | `src/bgllog/{models,train,embed}.py`, `scripts/{train,check_gpu,s04_make_handoff}.py`, `scripts/train_all.ps1`, `docs/GPU-HANDOFF-FRIEND.md`, notes (ID + EN) | 43 tests pass; train_all.ps1 untested on Windows |
| S05 | GPU hand-off, merge, embeddings | done | 2026-11-25 | `handoff/results/{lstm,gru}/`, `artifacts/models/{lstm,gru}/`, `reports/tables/dl_model_comparison.csv`, `reports/figures/dl_loss_curves.png`, notes (ID + EN) | RTX 5060/CUDA 12.8; all-window top-1 below bigram, UNK-free top-1 above |
| S06 | Clustering | done | 2026-11-25 | `artifacts/clusters/`, `configs/cluster_names.yaml`, `reports/tables/{clustering_metrics,clustering_k_sweep,cluster_profiles,cluster_mixing,cluster_names_all48}.csv`, `reports/figures/clu_*.png`, notes (ID + EN) | LSTM selected by validation tie-break; KMeans tag NMI 0.0959, HDBSCAN noise 21.46%; all 48 centroids named & grouped into 6 families (2026-12-06) |
| S07 | Evaluation + analysis | in progress | | `src/bgllog/evaluation.py`, `scripts/s07_evaluate.py`, `docs/limitations.md`, `reports/tables/{final_summary,eval_alert_coverage,eval_cluster_families,eval_tag_separation,eval_error_examples,eval_dl_loss_distribution}.csv`, `reports/figures/eval_*.png`, notes (ID + EN) | Core evaluation, named-cluster coverage, error examples & limitations done; `eval_anomaly_score`, `eval_val_vs_test` & `eval_window_size_sensitivity` await `BGL.log` (`windows_meta.parquet` & `parsed.parquet`) |
| S08 | Streamlit app | plan | | `docs/stages/S08-streamlit-app.md` | not started |
| S09 | Report draft + final check | plan | | `docs/stages/S09-report-defense-and-final-check.md` | not started |
| S10 | Progress deck (lecturer addition) | done | 2026-12-01 | `scripts/s10_build_slides.py`, `configs/slides.yaml`, `reports/slides/progress-fp.pptx`, `reports/slides/raw-log-example.png`, notes (ID + EN) | 15 slides in Indonesian, new dark theme, covers S00 to S07; every slide is script-generated, including the raw log slide |
| S11 | Break-it-on-purpose demos (lecturer addition) | todo | | | one scenario per student, chosen by Nafi. See `docs/04-lecturer-additions.md` |

## Decisions log

Record every deviation from the specs here (date, stage, what, why).

| Date | Stage | Decision | Reason |
|---|---|---|---|
| 2026-11-25 | S00 | GitHub repo is **public** (`DM-FP26/bgl-log-mining`), not private as the spec said | Nafi decided a public student project is fine |
| 2026-11-25 | S00 | Repo lives in `~/projects/bgl-log-mining` on Linux, Python 3.12 venv via `uv`; torch from the PyTorch **CPU** index | Spec assumed Windows; Nafi's machine only needs CPU torch (no CUDA, no multi-GB wheel) |
| 2026-11-25 | S00 | Git commits use the GitHub noreply email | The repo is public, so the author email would be visible to everyone |
| 2026-11-25 | all | Added S10 (slides) and S11 (break-it-on-purpose demos) | Lecturer's new requirements; details in `docs/04-lecturer-additions.md` |
| 2026-11-25 | S01 | `--sample` offset set to 3,000,000 in config; parser tolerates a missing node-repeat field and empty messages | Real data differs from the assumed layout (324 lines lack the repeat field; 34,470 messages are empty) |
| 2026-11-25 | S03 | Dropped pre-alert windows that contain alert lines from an earlier burst (214 of 820); itemset size capped at 4; C support counted directly; added time-matched-control and 70/30 temporal hold-out checks | Avoid circular mining; keep rules readable; a suspected time confound had to be tested (it did not hold up) |
| 2026-11-25 | S04 | Added baseline `repeat_last` and metric `top1_on_changes`; test metrics written for all windows AND UNK-free windows | Plain top-1 is inflated by repetition (repeat-last already scores 94 to 96%) |
| 2026-11-25 | S04 | Manual batching instead of a DataLoader | Whole train set fits on the device (53 MB); avoids Windows worker issues |
| 2026-11-25 | S02 | Added mask `HEXW` (bare hex words) and `NUM`; Drain3 fed unique messages only | 630 singleton templates before HEXW; unique-only is equivalent and about 20 s |
| 2026-11-25 | S02 | Test split has 60.5% UNK tokens (only 25,356 UNK-free test windows, 1,056 with alerts). Kept the spec split; test metrics are reported on all windows AND on the UNK-free subset | Concept drift: new event types after the train period |
| 2026-11-25 | S01 | BGL.zip already downloaded and extracted to `data/raw/` during planning. Line count 4,747,963 and alert count 348,460 match the expected figures exactly | Early inspection; S01 still runs its own audit and writes results.json |
| 2026-11-25 | S05 | Added pandas and editable project installation to the GPU setup; `requirements-train.txt` now includes pandas | Training initially failed to import `bgllog`, then failed to import pandas in the minimal training environment |
| 2026-12-01 | S10 | Deck covers only S00 to S06; S07 to S09 appear as `menyusul` with the stage list, no S07 numbers | Presenting only what the team can explain, per Nafi |
| 2026-12-01 | S10 | Deck cites two comparison papers instead of five, and drops app, evaluation and report artifacts from the repo | Nafi's scope call; the report plan keeps the five references in `docs/references.md` |
| 2026-12-01 | all | Working tree trimmed to S00 to S06 plus the S10 deck; S07 to S09 specs stay in `docs/stages/`, their implementations were removed | Nafi's scope call for the progress submission; the full S07, S08 and S09 code plus the report draft still exist in git history at `99403d8` |
| 2026-12-02 | S10 | Committed deck is team-edited: 13 slides, raw-log excerpt inserted as slide 4, page numbers 4 to 13 | Nafi wanted a real log excerpt in class; `s10_build_slides.py` builds the 12-slide base, so a rebuild drops the manual slide |
| 2026-12-06 | S06/S07 | Added `configs/cluster_names.yaml`, `cluster_names_all48.csv`, and named cluster figures; implemented partial S07 (`evaluation.py`, `s07_evaluate.py`, `limitations.md`) on committed artifacts | Makes all 48 centroids interpretable for the report/app without fabricating metrics that require missing local `windows_meta.parquet` / `parsed.parquet` |
| 2026-12-09 | S10 | Deck rebuilt in a new theme with 15 script-generated slides; adds raw-log slide, six cluster families, cluster naming, and loss distribution; supersedes the 13-slide manual-edit version | Team supplied a new deck design; keeping every slide in the script makes the deck reproducible |

## Next action

S00 to S06 (with named clusters) and S10 deck are done; S07 core evaluation and limitations are complete (remaining anomaly AUROC and window-size sensitivity checks run automatically once `BGL.log` is placed in `data/raw/` and `s01`–`s02` finish). Next: S08 (Streamlit app), S09 (final report & defense pack), and S11 demos. The S07/S08/S09 implementations from 2026-11-30 still exist in git history at `99403d8` (removed by the 2026-12-01 trim) and can be restored instead of rebuilt.
