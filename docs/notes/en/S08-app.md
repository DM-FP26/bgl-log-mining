# S08. Streamlit app

## Execution
1. `src/bgllog/infer.py`: parse, Drain3 `match(..., full_search_strategy="fallback")` with the persistence handler removed, vocabulary, windows, embedding, K-Means assignment, pattern matching.
2. `scripts/s08_build_demo.py` picked 10 test windows (alert and non-alert, 10 clusters) and wrote their raw lines, expected tokens and cluster, plus per-cluster UNK share, to `artifacts/demo_samples.json`. Needs `data/raw/BGL.log`.
3. `app/streamlit_app.py` (six pages), `.streamlit/config.toml` (localhost only, no usage stats, file watcher off), `tests/test_infer.py` (includes an AppTest render of every page).
4. Fresh-copy check: copied only committable files to a temp directory, new Python 3.12 venv, CPU torch then `pip install -r requirements.txt`, ran the self-test with `PYTHONPATH=src`, served the app, captured screenshots with Playwright (installed outside the project).

## Verification
- Self-test: 10/10 samples reproduce offline tokens and clusters.
- One-off check on 200,000 random lines (seed 42): event id agreement with `parsed.parquet` was 100% (not saved to a result file; do not quote in the report).
- All six pages rendered with no Streamlit exceptions.

## Deviations and caveats
- Screenshots use the default viewport, so long pages show only the top; `app_coba_model_hasil.png` shows the lower part of "Coba Model".
- `scripts/s08_app_selftest.py` needs the package installed (`pip install -e . --no-deps`) or `PYTHONPATH=src`.
- `app.team` is empty until names are provided.
- Not tested on Windows. Clicking a scatter point was not exercised by an automated test; the select box is the reliable path.

## Reproduction
```powershell
python scripts/s08_build_demo.py --force
python scripts/s08_app_selftest.py
streamlit run app/streamlit_app.py
```
