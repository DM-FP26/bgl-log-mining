# BGL Log Mining: Data Mining Final Project

> New to this repo? Start with [`real-dev/`](real-dev/README.md), the readable version of stages 0 to 6.

Clustering and pattern mining of Blue Gene/L supercomputer logs (Loghub) using LSTM/GRU sequence embeddings, with a Streamlit demo. UI and report are in Indonesian (numbers below use Indonesian formatting: `.` thousands, `,` decimals).

![App overview](reports/figures/app_ringkasan.png)

## Quick start (Windows, PowerShell)

```powershell
git clone https://github.com/DM-FP26/bgl-log-mining.git
cd bgl-log-mining
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e . --no-deps
streamlit run app/streamlit_app.py
```

The demo only needs the small artifacts committed under `artifacts/`. More in `app/README.md`.

## Results

| Item | Value |
|---|---|
| Log lines / templates / windows | 4.747.963 / 396 / 474.795 |
| Unknown tokens in the test period | 60,5% |
| Test top-1 (all windows): LSTM / GRU / bigram | 95,8% / 96,0% / 96,3% |
| Test top-1 (no unknown events): LSTM / GRU / bigram | 96,0% / 96,0% / 95,4% |
| K-Means alert-tag NMI: LSTM / GRU / bag-of-events / TF-IDF+SVD | 0,096 / 0,079 / 0,041 / 0,036 |
| LSTM loss as alert score, test AUROC (no unknown events) | 0,464 |
| Pre-alert association rules / sequential patterns | 83 / 293 |

**Read this honestly:** the sequence models are roughly on par with simple baselines, cluster agreement with alert tags is weak, the model loss does not detect alerts, and nothing here predicts failures. See `docs/limitations.md`.

![Evaluation overview](reports/figures/eval_overview.png)

## Where things are

- Report draft (Indonesian): `reports/laporan-draft.md`; every number: `reports/results.json`
- Defense pack and mock viva: `docs/defense-pack-id.md`, `docs/mock-viva.md`
- Specs and progress: `docs/`, `docs/PROGRESS.md`

## Rebuilding

Place `BGL.log` under `data/raw/`, then run `scripts/s01_*.py` to `s03_*.py`, train on a GPU (`docs/GPU-HANDOFF-FRIEND.md`), then `s05` to `s09`. Tests: `pytest -q`.

## Dataset and citation

BGL logs come from Loghub (J. Zhu, S. He, P. He, J. Liu, M. R. Lyu, "Loghub: A Large Collection of System Log Datasets for AI-driven Log Analytics", IEEE ISSRE 2023). See `docs/references.md`.
