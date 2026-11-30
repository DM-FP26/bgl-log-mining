# PROGRESS

Claude Code updates this file at the end of every stage. Status values: `todo`, `in progress`, `waiting`, `blocked`, `done`.

| Stage | Name | Status | Date finished | Key artifacts | Notes / blockers |
|---|---|---|---|---|---|
| S00 | Setup and scaffolding | done | 2026-11-25 | `pyproject.toml`, `src/bgllog/io.py`, `configs/`, `requirements.lock.txt`, `docs/notes/S00-setup.md` | 20 tests pass; repo public in DM-FP26 |
| S01 | Data acquisition + EDA | done | 2026-11-25 | `scripts/s01_download_and_eda.py`, `src/bgllog/parsing.py`, `reports/tables/*`, `reports/figures/eda_*.png`, `docs/notes/S01-data-and-eda.md` | 27 tests pass; counts match published figures exactly |
| S02 | Preprocessing | done | 2026-11-25 | `scripts/s02_preprocess.py`, `src/bgllog/windows.py`, `data/processed/templates.csv`, `artifacts/drain3_state.bin`, `artifacts/vocab.json`, `handoff/windows.npz`, notes (ID + EN) | 396 templates, 474,795 windows; test split has 60.5% UNK tokens (concept drift), see decisions |
| S03 | Pattern mining | done | 2026-11-25 | `scripts/s03_patterns.py`, `src/bgllog/patterns.py`, `reports/tables/{frequent_itemsets,association_rules,sequential_patterns_prealert,pattern_examples}.csv`, `artifacts/patterns/*`, `reports/figures/pat_*.png`, notes (ID + EN) | 606 P + 606 C windows, 83 rules, 293 sequences; 4 honesty checks pass; low recall |
| S04 | Training code + handoff package | done | 2026-11-25 | `src/bgllog/{models,train,embed}.py`, `scripts/{train,check_gpu,s04_make_handoff}.py`, `scripts/train_all.ps1`, `docs/GPU-HANDOFF-FRIEND.md`, notes (ID + EN) | 43 tests pass; train_all.ps1 untested on Windows; GPU teammate account still to confirm |
| S05 | GPU hand-off, merge, embeddings | done | 2026-11-25 | `handoff/results/{lstm,gru}/`, `artifacts/models/{lstm,gru}/`, `artifacts/embeddings/*`, `reports/tables/dl_model_comparison.csv`, `reports/figures/dl_loss_curves.png`, notes (ID + EN) | RTX 5060/CUDA 12.8; models pushed on `gpu-run`; all-window top-1 below bigram, UNK-free top-1 above |
| S06 | Clustering | done | 2026-11-25 | `artifacts/clusters/`, `reports/tables/clustering_*.csv`, `reports/figures/clu_*.png`, notes (ID + EN) | LSTM selected by validation tie-break; KMeans tag NMI 0.0959, HDBSCAN noise 21.46%; 51 tests pass, 1 skipped |
| S07 | Evaluation + analysis | done | 2026-11-30 | `scripts/s07_evaluate.py`, `src/bgllog/evaluation.py`, `reports/tables/{final_summary,eval_*}.csv`, `reports/figures/eval_*.png`, `docs/limitations.md`, notes (ID + EN) | 56 tests pass; LSTM chosen on val loss; loss score does not detect alerts on UNK-free windows; most test alerts fall in mixed clusters |
| S08 | Streamlit app | done | 2026-11-30 | `app/`, `src/bgllog/infer.py`, `scripts/{s08_build_demo,s08_app_selftest}.py`, `artifacts/demo_samples.json`, `reports/figures/app_*.png`, notes (ID + EN) | 69 tests pass; self-test passes in a fresh copy with a new venv (Linux; Windows untested); team names not filled in |
| S09 | Report draft + defense pack + final check | done | 2026-11-30 | `reports/laporan-draft.md`, `docs/{defense-pack-id,mock-viva,final-check}.md`, `docs/templates/`, `scripts/s09_build_report_data.py`, `README.md` | 71 tests pass; names blank; publisher pages not opened; Windows untested; push and `v1.0` tag await Nafi |
| S10 | Presentation slides (lecturer addition) | todo | | | after S08; needs Nafi's .pptx template. See `docs/04-lecturer-additions.md` |
| S11 | Break-it-on-purpose demos, one per student (lecturer addition) | todo | | | scenarios chosen by Nafi after S08. See `docs/04-lecturer-additions.md` |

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
| 2026-11-25 | S02 | Test split has 60.5% UNK tokens (only 25,356 UNK-free test windows, 1,056 with alerts). Kept the spec split; **report test metrics on all windows AND on the UNK-free subset** | Concept drift: new event types after the train period. Revisit (evaluate on val, or blocked folds) only if the UNK-free subset is too small in S06/S07 |
| 2026-11-25 | S01 | BGL.zip already downloaded and extracted to `data/raw/` during planning. Line count 4,747,963 and alert count 348,460 match the expected figures exactly | Early inspection; S01 still has to run its own audit and write results.json |
| 2026-11-25 | S05 | Added pandas and editable project installation to the GPU setup; `requirements-train.txt` now includes pandas | Training initially failed to import `bgllog`, then failed to import pandas in the minimal training environment |
| 2026-11-30 | S07 | Window-size sensitivity uses a subsample, the S06 k, the S02 vocabulary and the size-20 LSTM; size 20 re-run the same way | Cheap and comparable, as the spec allows |
| 2026-11-30 | S07 | Added `unk_share_only` anomaly scorer and contract alias keys in `results.json` | The test loss score is confounded by UNK; contract names differed from S01 key names |
| 2026-11-30 | S07 | Two of three "right" error examples are normal windows; corrected the S06 description of cluster 34 | Only one test cluster is mostly alerts; cluster 34 is 96.8% UNK |
| 2026-11-30 | S08 | Added `s08_build_demo.py`; app binds to localhost; self-test needs `pip install -e . --no-deps` | Demo samples must be reproducible; avoid exposing the demo on the network |
| 2026-11-30 | S09 | Documents are rendered from `docs/templates/`; references renumbered to report order and checked via Crossref/OpenAlex; `v1.0` tag and push held for approval | Keeps numbers consistent; publishing is Nafi's call |

## Next action

S00 to S09 are complete. Waiting on Nafi: names, push approval, the .pptx template (S10), then S11 scenarios.
