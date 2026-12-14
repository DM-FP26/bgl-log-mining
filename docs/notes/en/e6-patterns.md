# E6 - Pattern mining (skipped)

Status: **skipped by the E2 decision**, not an experimental failure.
Date: 2026-12-14
Branch: `eda-driven`

## What would have been done

Find event chains that frequently occur just before alerts, with time-matched
controls, then report support, confidence, lift, recall, and stability on a
temporal hold-out.

## Why it was skipped

| E1 check | number | consequence |
|---|---|---|
| `e1_09_prealert_overlap.csv` | 99.72% of alerts have another alert within the previous 60 s (mean 658) | pre-alert windows are almost always circular |
| `e1_04_burstiness.csv` | only 968 storm-start alerts at a 60 s gap | target population too small |
| `e1_05_alert_nodes_top20.csv` | one node contributes 43.7% of alerts | mined "patterns" would be that storm |
| `e1_10_pattern_viability.csv` | highest pair lift 231 but on only 66 minutes | support cannot carry a general claim |

The spec gate for E6: proceed only if the E1 viability check passed. It did
not, so the branch was closed before any test number was used.

## What we gave up

"Which patterns precede alerts" stays unanswered. The report must state this as
a limitation, not omit it.

## Reopening it

Requires a dated memo in `docs/decisions/DECISION-LOG.md` with new evidence, not
an edit of row 15. The plausible trigger: better storm segmentation, or data
outside the November-January window.

## Evidence

- `reports/tables/e1_04_burstiness.csv`
- `reports/tables/e1_09_prealert_overlap.csv`
- `reports/tables/e1_10_pattern_viability.csv`
- `docs/decisions/DECISION-LOG.md` row 15
