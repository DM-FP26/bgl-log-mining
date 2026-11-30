# S09. Report draft, defense pack, final check

## Execution
1. `scripts/s09_build_report_data.py` collects values from `reports/results.json`, tables and configs, writes `reports/report_data.md` and `reports/FIGURES-INDEX.md`, and renders `docs/templates/*` into the report, defense pack, mock viva and README. Unknown placeholders fail.
2. New table `reports/tables/eval_unk_top_events_test.csv` (computed from `parsed.parquet` over the test line range) documents what the unknown events are.
3. Verified reference metadata with the Crossref and OpenAlex APIs; LAnoBERT findings come from its arXiv abstract. Filled the open fields and renumbered `docs/references.md` to the report order.
4. `tests/test_report.py` checks that all templates render.

## Reproduction
```powershell
python scripts/s09_build_report_data.py --sample   # render in memory only
python scripts/s09_build_report_data.py --force
python scripts/s09_build_report_data.py --check
pytest -q
```

## Caveats
See `docs/final-check.md`.
