# E4 - Representations and baselines

Status: done. Sequence-model result: **negative** against the pre-registration.
Date: 2026-12-13
Branch: `eda-driven`

## Goal

Prepare two candidate representations for the core clustering question:
TF-IDF+SVD(64) and GRU embeddings. As a supporting check, E4 evaluates
next-event prediction: how far does a sequence model beat cheap baselines.

## Commands

```bash
python scripts/e4_baselines.py --force     # baselines + TF-IDF/SVD
python scripts/e4_train_gru.py --device cuda --epochs 15
python -m pytest tests/ -q
```

GRU training ran on a teammate's laptop (GPU), not on this machine.

## Baselines (validation, next-event top-1)

| model | all positions | UNK-free | changed positions |
|---|---|---|---|
| majority_next | 0.0000 | 0.0000 | 0.0000 |
| repeat_last | 0.8680 | 0.8432 | 0.0000 |
| bigram | **0.8877** | **0.8650** | **0.2644** |

`majority_next` is 0 on validation because the most frequent train target
does not occur as a next event there. The baseline to beat is bigram.

## GRU

| run | best epoch | all positions | UNK-free | changed positions |
|---|---|---|---|---|
| `e4_20261210_201742` | 7 of 15 | 0.8961 | 0.8762 | 0.3678 |
| delta vs bigram | | **+0.0084** | +0.0112 | +0.1034 |

Pre-registered criterion: at least **+0.02** on all positions.
Observed: **+0.0084**. The sequence model **fails** the bar.

Changed positions improve by +0.1034 (10.3 points). That is a real signal that
the GRU captures local order, but it was not the registered criterion, so it
is reported as a secondary finding, not a win.

## Verification

The run arrived as a zip from a teammate. What was checked:

| check | result |
|---|---|
| `best.pt` loads under torch 2.15.0+cpu | yes |
| re-evaluated on our validation data | 0.8961 / 0.8762 / 0.3678, exact match |
| `config.json` | matches E2 defaults (15 epochs, 256 batch, lr 1e-3, 32/64, vocab 921) |
| bigram numbers in `metrics.json` | identical to `e4_baselines.csv` to 4 decimals |
| `test_used` | false |
| sha256 zip / best.pt | `0911b4fc...` / `aed13983...` |

The first epoch of their first attempt was lost to the `model.train()` bug.
That bug was ours, fixed in commit `8fd0738`; the shipped run uses the same
one-line patch. It is not a resumed run.

## Environment

| | GPU run | project pin |
|---|---|---|
| Python | 3.11.9 | 3.12 |
| torch | 2.11.0+cu128 | 2.15.0 |
| numpy | 2.4.6 | 2.5.5 |
| device | RTX 5060 Laptop, CUDA 12.8 | CPU |

The divergence is recorded, not hidden. The checkpoint still loads and the
numbers reproduce under torch 2.15, but the run is not bit-identical to the
pinned environment.

## Risks and notes

- The +0.84 point win is small; most of it comes from changed positions,
  which are only about 13% of target positions.
- The bigram baseline is very strong (0.8877). That is itself a finding: this
  data is dominated by repeated events, not long-range order.
- No test numbers at this stage. Test has not been touched once.

## Outputs

- `reports/tables/e4_baselines.csv`
- `reports/tables/e4_representations.json`
- `reports/tables/e4_gru_validation.json`
- `reports/tables/e4_summary.csv`, `e4_gru_history.csv`
- raw run under `artifacts/runs/e4_20261210_201742/` (not committed)

## Next

E5 answers the core clustering question with the two pre-registered candidate
representations: TF-IDF+SVD(64) and GRU embeddings. The GRU missing the
next-event prediction criterion does not disqualify its embeddings as a
clustering candidate; E5 chooses between them on validation (result: GRU
embeddings k=15, silhouette 0.7562 vs TF-IDF+SVD k=17, 0.6413).
