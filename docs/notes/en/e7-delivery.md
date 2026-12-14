# E7 - Delivery and scenario annex

Status: **done**, including the A/B/C scenario annex.
Date: 2026-12-14
Branch: `eda-driven`

## What was done

- `reports/results.json` (schema v3) assembled by `scripts/e7_results.py`
  from stage tables; every number in the report and notes comes from it.
- Bilingual report: `docs/report.md` (id) and `docs/en/report.md` (en).
- Schema tests guard the discipline: negatives recorded as negative, test
  read exactly once, annex labelled exploratory.
- E2 annex: the three pre-registered scenarios run after the freeze.

## Annex results (exploratory, validation only, test not read)

| scenario | question | result |
|---|---|---|
| A windows 20/30/60 | does the baseline ranking change | no; bigram > repeat-last > majority at every size; the 30 row reproduces the locked numbers exactly |
| B storm node | is clustering carried by one storm | not on validation: the storm node dominates zero validation windows (its alerts are all in train); removing it from the fit slightly raises NMI |
| C masks off | does masking help or hide signal | helps: exact messages explode vocab 921 → 65,319, validation UNK 19.44% → 70.55%, bigram 0.8877 → 0.8359, binary NMI 0.0845 → 0.0000 |

The annex changed no reported configuration, per the E2 lock. Storm
dominance on test stays a declared limitation, not a proven cause; proving
it would require reading test again, and that did not happen.

## Evidence

- `reports/tables/e7_annex_a_windows.csv`, `e7_annex_b_nodes.csv`,
  `e7_annex_c_masks.csv`, `e7_annex_summary.json`
- `reports/results.json` → `exploratory_annex`
- `reports/tables/e5_test_lock.json` (test once, unchanged)
- `scripts/e7_annex_scenarios.py` (the rescan asserts equality with the
  locked `windows_X` before any scenario runs)
