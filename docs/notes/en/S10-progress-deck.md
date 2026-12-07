# S10. Progress deck

## Goal
Produce the Indonesian progress deck for lecturer meeting 14 (2 December 2026) from real results only, covering stages S00 to S06 and marking S07 to S09 as `menyusul`.

## Execution
1. `configs/slides.yaml` holds the course, event, date, title, five team members with NRP and focus, and the three-line timeline.
2. `scripts/s10_build_slides.py` reads `reports/results.json`, `reports/tables/cluster_profiles.csv`, `reports/tables/cluster_mixing.csv`, `reports/tables/association_rules.csv`, and figures from `reports/figures/`, then writes `reports/slides/progress-fp.pptx` with 12 base slides and speaker notes.
3. The committed deck is the team-edited 13-slide version: a real `BGL.log` excerpt was inserted as slide 4 and page numbers shifted to 4 to 13. `reports/slides/raw-log-example.png` is kept next to the deck as provenance.
4. Slide order: title, team, background, raw log excerpt, comparison papers, dataset, EDA, preprocessing, method, pattern results, cluster results, plan (S07 to S09 `menyusul`), references.

## Numbers shown (all from `reports/results.json`)
- Dataset: 4,747,963 lines, 396 templates, 474,795 windows.
- Test `UNK` token share: 60.47% (`preprocessing.per_split.test.unk_ratio`).
- LSTM test top-1: 95.77% all windows vs bigram 96.27%; UNK-free 96.03% vs 95.37%; on non-repeating transitions, UNK-free 45.03% vs 30.10%.
- Clustering: best deep representation LSTM with `k=48`, alert-tag NMI 0.0959 (`clustering_summary.metrics`); HDBSCAN noise ratio 21.46%.
- Patterns: 83 association rules, 293 sequential patterns, 606 pre-alert and 606 control windows.

## Caveats
- The script does not reference `raw-log-example.png`; slide 4 exists only in the committed `.pptx`. Rebuilding with `python scripts/s10_build_slides.py` drops that slide and renumbers pages, so re-insert it afterward or keep the committed file.
- `docs/04-lecturer-additions.md` schedules slides after S08, but Nafi decided to present progress early with S00 to S06 only (recorded in the `docs/PROGRESS.md` decisions log).
- Only two comparison papers appear (Loghub, ISSRE 2023; Aziz and Munir, IEEE Access 2024); the five references remain in `docs/references.md` for the report.
- The timeline in `configs/slides.yaml` marks S07 and S08 as `berjalan` as of 2 December 2026; S07 is only partly done.

## Reproduce
```powershell
python scripts/s10_build_slides.py
```
This rebuilds the 12-slide base from current `reports/results.json`; then re-insert the raw-log slide if the 13-slide version is needed.
