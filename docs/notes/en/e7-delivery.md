# E7 - Delivery, results, and scenario annexes

Status: **done**, including annexes A/B/C/D/E.
Date: 2026-12-15
Branch: `eda-driven`

## Goal

Consolidate every stage number into `reports/results.json` (schema v3) as the
single source, produce the bilingual report, and run exploratory annexes
without changing frozen decisions. The main project deliverables are the
clustering answer (E5), the drift diagnostic (Annex D), and the two named
cluster maps (Annex E).

## What was done

- `reports/results.json` (schema v3) is assembled by `scripts/e7_results.py`
  from stage tables; every report number comes from it.
- Bilingual report: [`docs/report.md`](../../report.md) (id) and
  [`docs/en/report.md`](../../en/report.md) (en).
- Scenario evidence cards: [`docs/scenarios.md`](../../scenarios.md) and
  [`docs/en/scenarios.md`](../../en/scenarios.md).
- Cluster naming: [`docs/cluster-names.md`](../../cluster-names.md) and
  [`docs/en/cluster-names.md`](../../en/cluster-names.md).
- E2 annexes (A/B/C) and memos D/E ran after the freeze; official test was
  not re-read by D/E.

## Annex results (exploratory)

| ID | question | result | evidence |
|---|---|---|---|
| A / S3 | does window size 20/30/60 change ranking? | no; bigram 0.8877 at all sizes, size-30 row reproduces locked numbers | `e7_annex_a_windows.csv`, `e7_annex_summary.json` |
| B / S2 | is clustering carried by the storm node? | not on validation; storm dominates 0 validation windows; drop/cap raises NMI slightly | `e7_annex_b_nodes.csv`, `e7_annex_summary.json` |
| C / S1 | does masking help? | yes; vocab 921 → 65,319, validation UNK 19.44% → 70.55%, bigram 0.8877 → 0.8359, binary NMI 0.0845 → 0.0000 | `e7_annex_c_masks.csv`, `e7_annex_summary.json` |
| D / S4 | is drift the cause of the negative? | demonstrated; D_test UNK 0.21% vs 68.45%, GRU tag NMI 0.7521 (k=20) / 0.7322 (k=15) vs 0.0731 | `e7_annex_d_summary.json`, `e7_annex_d_*.csv`, memo 2026-12-14 |
| E | post-hoc cluster names | interpretation layer; LLM-assisted names, human-audited; no refit; official vs D maps separate | `e_annex_*.csv`, `e_annex_e_summary.json`, memo 2026-12-15 |

Annexes did not change the reported configuration, per the E2 lock. Storm
dominance on test stays a declared limitation, not a proven cause.

## Evidence

- `reports/results.json` → all stage keys + `exploratory_annex`
- `reports/tables/e7_annex_summary.json`, `e7_annex_d_summary.json`,
  `e7_annex_a_windows.csv`, `e7_annex_b_nodes.csv`, `e7_annex_c_masks.csv`,
  `e7_annex_d_*.csv`, `e_annex_*.csv`, `e_annex_e_summary.json`
- `reports/tables/e5_test_lock.json` (test once, unchanged)
- `scripts/e7_annex_scenarios.py`, `scripts/e7_annex_d_random_split.py`,
  `scripts/e7_annex_e_cluster_naming.py`, `scripts/e7_results.py`
- [`docs/en/scenarios.md`](../../en/scenarios.md), [`docs/en/cluster-names.md`](../../en/cluster-names.md)
