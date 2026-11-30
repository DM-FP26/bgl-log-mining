# S07. Evaluation and analysis

## Execution
1. Embeddings were absent locally (gitignored). Regenerated them with `python scripts/s05_extract_embeddings.py --force` (about 5 minutes on 4 CPU cores). `reports/results.json` came out unchanged; only `dl_loss_curves.png` differed in bytes and was restored from git.
2. Added `src/bgllog/evaluation.py` (schema check, anomaly metrics, per-tag separation), `tests/test_results_schema.py`, `scripts/s07_evaluate.py`, and the `evaluation` block in `configs/default.yaml`.
3. Computed per-window mean next-event loss for LSTM and GRU on val and test (cache: `artifacts/embeddings/s07_window_loss.npz`).
4. Re-assigned val/test windows with the saved S06 LSTM K-Means bundle for the error analysis.
5. Window-size sensitivity: rebuilt windows (size 10/20/40, step = size/2) from `parsed.parquet` with the S02 vocabulary, subsampled 40k/10k/20k train/val/test, kept the S06 k per representation, 3 seeds. Size 20 uses the same subsampling so rows are comparable. The LSTM was reused as trained (size 20).
6. Added contract keys without renaming: `dirty_data.non_utf8_lines`, `dirty_data.timestamp_out_of_order`, `sanity.chance_baselines`, `sanity.seeds_checked`, and the new `evaluation` section. S07 exits non-zero if the schema check fails.

## Results (see `reports/tables/final_summary.csv`)
| Check | Result |
|---|---|
| App model (lowest val loss) | LSTM 0.3713 vs GRU 0.4109 |
| Test top-1, all: LSTM / GRU / bigram / repeat-last | 0.9577 / 0.9603 / 0.9627 / 0.9576 |
| Test top-1, UNK-free: same order | 0.9603 / 0.9602 / 0.9537 / 0.9431 |
| LSTM loss AUROC: val all / test all / test UNK-free | 0.475 / 0.583 / 0.464 |
| UNK share alone, test all, AUROC | 0.591 |
| Alert windows in mostly-alert clusters (test) | 518 of 6,005 (one cluster, 38) |
| Test tag NMI at window size 10/20/40, LSTM (subsample) | 0.073 / 0.077 / 0.063 (SD 0.021-0.025) |
| Same for bag-of-events | 0.038 / 0.039 / 0.037 |

## Interpretation and caveats
- The test-all AUROC above 0.5 is explained by UNK tokens: the trivial UNK-share score does as well as the model. Do not present the loss as an anomaly detector.
- Cluster 34 holds 43,870 of 71,216 test windows and 96.8% of its tokens are UNK. The S06 profile lists only known events (PAD/UNK are excluded from top events), so its S06 description was misleading; a correction was added to the S06 notes.
- The higher test silhouette is probably an artifact of many identical all-UNK windows (not tested directly).
- The S06 headline tag NMI (0.0959) is the seed-42 value. S06 stored seed means only for binary-alert NMI/ARI; the subsample run here shows a sizeable seed spread for LSTM.
- Only one cluster is mostly alerts, so two of the three "right" examples are normal windows.

## Reproduction
```powershell
python scripts/s05_extract_embeddings.py --force   # only if artifacts/embeddings is empty
python scripts/s07_evaluate.py --sample
python scripts/s07_evaluate.py                     # add --force to recompute caches
python scripts/s07_evaluate.py --figures
python -m pytest -q
```
`--figures` redraws the three `eval_*.png` files. It still needs the processed windows, and computes the loss cache if it is missing.
