# S10. Progress deck

## Goal
Produce the Indonesian progress deck for the lecturer from real results only, in a readable dark theme, covering S00 to S07 and marking S08, S09 and S11 as `menyusul`.

## Execution
1. `configs/slides.yaml` holds the course, event, date, title, five team members with NRP and focus, and the timeline.
2. `scripts/s10_build_slides.py` reads `reports/results.json`, `reports/tables/cluster_profiles.csv`, `eval_cluster_families.csv`, `eval_alert_coverage.csv`, `eval_tag_separation.csv`, and `association_rules.csv`, plus figures under `reports/figures/`, and writes `reports/slides/progress-fp.pptx`.
3. The script builds all 15 slides itself, including the raw log slide from `reports/slides/raw-log-example.png`; there is no manual post-edit step.
4. Slide order: 1 cover, 2 team, 3 raw log shape, 4 background, 5 comparison papers, 6 dataset, 7 EDA, 8 preprocessing, 9 end-to-end pipeline, 10 next-event model, 11 pattern and model results, 12 six cluster families, 13 cluster naming plus loss distribution, 14 plan, 15 references.

## Numbers shown (all from `reports/results.json` and `reports/tables/`)
- Dataset: 4,747,963 lines, 396 templates, 474,795 windows.
- Clusters: 15 of 24 GRU centroids active in test, grouped into 6 families; the UNK family (`#20, #12`) holds 40.7% of test windows with 99.1% UNK tokens.
- Alert coverage: 1 mostly-alert cluster (`#16 ciod login failure`, 3,320 windows, 87.9% alerts), capturing 48.58% of all test alert windows.
- Patterns: 83 rules, 293 sequences; top rule support 0.0421, confidence 1.0000, lift 2.0000.
- Model: LSTM test top-1 95.77% all windows, 96.03% UNK-free, 45.03% on changes; bigram 30.10% on changes.
- Cluster alert-tag NMI 0.179 (GRU, k=24); the slide states clusters separate message types, not alert status.

## Caveats
- `docs/04-lecturer-additions.md` schedules slides after S08, but Nafi decided to present progress early; the deck includes S07 results before the app exists.
- The plan slide marks S07 as done, while `eval_val_vs_test` and `eval_window_size_sensitivity` are not yet produced by the S07 script (`eval_anomaly_score` now runs on the full local data). Do not claim S07 is complete in the defense.
- Only two comparison papers appear, plus the dataset origin paper (Oliner and Stearley, DSN 2007); the five references stay in `docs/references.md`.
- The earlier 13-slide deck needed a manual raw-log slide; this 15-slide version is fully script-generated, so a rebuild reproduces the committed file.

## Reproduce
```powershell
python scripts/s10_build_slides.py
```
This rebuilds all 15 slides from current `reports/results.json` and the tables listed above.
