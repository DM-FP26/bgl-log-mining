# BGL Log Mining: Data Mining Final Project

Clustering and pattern mining of Blue Gene/L supercomputer logs (Loghub) using LSTM/GRU sequence embeddings. Numbers below use Indonesian formatting: `.` thousands, `,` decimals.

Status: S00 to S06 are done (data audit, preprocessing, pattern mining, GPU training, clustering; the primary clustering is GRU k=24 with 24 named centroids). S07 core evaluation, named clusters and the anomaly AUROC are done; `eval_val_vs_test` and `eval_window_size_sensitivity` are still missing. S08 and S09 are specs only (`docs/stages/`). The S10 progress deck is done (`reports/slides/progress-fp.pptx`); S11 is still open. Per-stage notes are in `docs/notes/`.

## Results

| Item | Value |
|---|---|
| Log lines / templates / windows | 4.747.963 / 396 / 474.795 |
| Unknown tokens in the test period | 60,5% raw, 25,1% after OOV template backoff |
| Test top-1 (all windows): LSTM / GRU / bigram | 95,8% / 96,0% / 96,3% |
| Test top-1 (no unknown events): LSTM / GRU / bigram | 96,0% / 96,0% / 95,4% |
| K-Means alert-tag NMI: LSTM / GRU (primary) / bag-of-events / TF-IDF+SVD | 0,156 / 0,179 / 0,041 / 0,036 |
| Active clusters in test / named centroids | 15 / 24 in 6 families |
| Pre-alert association rules / sequential patterns | 83 / 293 |

**Read this honestly:** the sequence models are roughly on par with a simple bigram baseline; the OOV backoff raised cluster agreement with alert tags (tag NMI 0,179 for GRU k=24) but it is still far from a detector, and nothing here predicts failures.

## Where things are

- Pipeline modules: `src/bgllog/`; entry points `scripts/s01_*.py` to `s07_*.py`
- Slides: `scripts/s10_build_slides.py` reads `configs/slides.yaml` and writes `reports/slides/progress-fp.pptx`
- Numbers: `reports/results.json` is the single source of truth; figures and tables under `reports/`
- Specs, notes and progress: `docs/`, `docs/PROGRESS.md`
- Architecture map: `docs/ARCHITECTURE.md`

## Rebuilding

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e . --no-deps
pytest -q
```

Place `BGL.log` under `data/raw/`, run `scripts/s01_*.py` to `s03_*.py`, train on a GPU (`docs/GPU-HANDOFF-FRIEND.md`), then `s04` to `s06`, then `python scripts/s07_evaluate.py`. Rebuild the deck with `python scripts/s10_build_slides.py`; it regenerates all 15 slides from `reports/results.json` and the tables (see `docs/notes/S10-progress-deck.md`).

## Dataset and citation

BGL logs come from Loghub (J. Zhu, S. He, P. He, J. Liu, M. R. Lyu, "Loghub: A Large Collection of System Log Datasets for AI-driven Log Analytics", IEEE ISSRE 2023). See `docs/references.md`.
