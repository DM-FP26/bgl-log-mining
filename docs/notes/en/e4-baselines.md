# E4 - Representations and baselines

Status: baselines done; the GRU run is delegated to a friend's laptop and not
in yet.
Date: 2026-12-10
Branch: `eda-driven`

## Goal

Establish the floor a model must clear: next-event prediction inside a
window. No test data is read.

## Baselines (train and validation)

Source: `reports/tables/e4_baselines.csv`. Top-1 accuracy per position.

| model | split | all | UNK-free | change positions |
|---|---|---|---|---|
| majority | train | 51.40% | 51.50% | 3.39% |
| repeat-last | train | 88.82% | 88.83% | 0.00% |
| bigram | train | 91.17% | 91.16% | 26.37% |
| majority | validation | 0.00% | 0.00% | 0.00% |
| repeat-last | validation | 86.80% | 84.32% | 0.00% |
| bigram | validation | 88.77% | 86.50% | 26.44% |

Positions: 3,210,097 train, 698,407 validation.

## Count representation

- TF-IDF fitted on train, SVD to 64 dimensions.
- Explained variance 94.8%.
- Saved at `artifacts/e4/tfidf_svd_train.npy` and `..._validation.npy`
  (not committed).

## Key findings

- **Majority collapses to 0% on validation.** The most frequent train
  template never appears in the validation period. Global frequency does not
  carry across time.
- **Repeat-last is already 86.8% on validation.** Events repeat inside a
  window; that is the number to beat, not a random baseline.
- **Bigram adds only +1.97 points** over repeat-last on all positions, but
  26.4% on change positions. That is where order is actually tested.

## GRU training

Code: `scripts/e4_train_gru.py`. E2 rules: fit on train, select the epoch on
validation, never touch test (the script has no test path).

- per-epoch checkpoints: `last.pt` (atomic write), `best.pt`, `history.csv`,
  `config.json`, `env.json`, `metrics.json`
- resume: `python scripts/e4_train_gru.py --resume artifacts/runs/e4_...`
- epoch selection: validation top-1 over all positions
- pre-registered bar: at least +2 points over bigram on validation

Status: code and the resume path were verified locally (CPU, small sample;
resume continued at the correct epoch). Official numbers wait for the GPU
laptop.

## Bundle for the friend

`python scripts/export_training_bundle.py` writes
`dist/e4_training_bundle.zip` (2.1 MB): windows, meta, vocab, the E3 manifest,
and a README with sha256, commands, and the "do not touch test" rule.

## Risks

- GPU is not bit-identical to CPU; the environment is recorded in `env.json`.
- Do not judge the model on a small sample; `--limit` only checks the plumbing.
- If the GRU fails the +2 point bar, that is a reported negative result, not a
  reason to add epochs until it wins.

## Next

When the GPU run lands: fill `reports/tables/e4_metrics.json`, compare with the
baselines, then E5 uses the representation chosen on validation.
