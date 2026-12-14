# BGL log mining - EDA-driven rebuild

Rebuild of the BGL log-mining project where every preprocessing and
modeling parameter is justified by evidence produced in EDA, and the
decision log records why.

Binding specification: [`docs/V2-SPEC.md`](docs/V2-SPEC.md).

Report: [`docs/report.md`](docs/report.md) (Indonesian) /
[`docs/en/report.md`](docs/en/report.md) (English).
All numbers come from [`reports/results.json`](reports/results.json).

## Pipeline

| Stage | Purpose | Status |
|---|---|---|
| E0 | setup and dataset verification | done |
| E1 | EDA, ten analyses | done |
| E2 | decision lock and pre-registration | locked 2026-12-09 |
| E3 | preprocessing | done |
| E4 | representations and baselines | done (GRU negative) |
| E5 | clustering | done (negative) |
| E6 | pattern mining (conditional) | skipped, documented |
| E7 | delivery and report | done |

## Quickstart

```bash
python -m venv .venv
. .venv/bin/activate          # PowerShell: .\.venv\Scripts\Activate.ps1
python scripts/e0_setup.py            # verify the log, write the manifest
python scripts/e0_setup.py --sample   # fast partial scan
python scripts/e0_setup.py --force    # recompute
python scripts/e1_eda.py all --force  # E1: parquet + ten analyses
python scripts/e1_eda.py all --sample 200000 --force   # fast path
python scripts/e3_preprocess.py --force   # E3: parser, masks, windows, split
python scripts/e4_baselines.py            # E4 baselines + SVD
python scripts/e4_train_gru.py --device cpu --limit 2000 --epochs 1   # smoke
python -m pytest tests/ -q                # all checks
```

Guided tour of the E1 evidence: `notebooks/e1_eda_tour.ipynb` (needs the
`e1_eda.py prep` run first).

## Rules in short

- raw data never committed; see `.gitignore`
- no parameter without an EDA artifact behind it
- nothing fitted or tuned on test
- negative results are reported
- `reports/results.json` is the single source of truth for numbers
