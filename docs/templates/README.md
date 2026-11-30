# BGL Log Mining: Data Mining Final Project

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
| Log lines / templates / windows | {{n_lines}} / {{n_templates}} / {{n_windows}} |
| Unknown tokens in the test period | {{unk_test}} |
| Test top-1 (all windows): LSTM / GRU / bigram | {{lstm_test_top1}} / {{gru_test_top1}} / {{bigram_test_top1}} |
| Test top-1 (no unknown events): LSTM / GRU / bigram | {{lstm_test_unk_free_top1}} / {{gru_test_unk_free_top1}} / {{bigram_test_unk_free_top1}} |
| K-Means alert-tag NMI: LSTM / GRU / bag-of-events / TF-IDF+SVD | {{lstm_nmi}} / {{gru_nmi}} / {{bow_nmi}} / {{tfidf_svd_nmi}} |
| LSTM loss as alert score, test AUROC (no unknown events) | {{auroc_lstm_test_unk_free}} |
| Pre-alert association rules / sequential patterns | {{n_rules}} / {{n_sequential_patterns}} |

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
