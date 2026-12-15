# E2 - Decision lock

Status: **frozen 2026-12-09** by commit; later changes are dated memos in the
decision log only.
Full decision file: `docs/decisions/DECISION-LOG.md` (15 rows).

## What is locked

| Group | Decision |
|---|---|
| reading the file | structural parser; 10 broken lines dropped and recorded; empty messages stay as `<EMPTY>` |
| masks and templates | numbers, hex, MAC, IP, node ids to placeholders; deterministic train-only templates, no Drain3 |
| windows | 30 events, step = size (no overlap) |
| split | chronological 70/15/15 cut at gaps of at least 1 hour: 3,320,804 / 722,517 / 704,632 events |
| vocabulary | templates with at least 5 train occurrences (920 ids) plus one UNK |
| label | binary alert as primary; 41 tags as secondary; severity only as a baseline |
| model | majority, repeat-last and bigram baselines, then a small GRU |
| clustering | TF-IDF + SVD(64) primary, GRU embeddings as comparison; KMeans, k in 2..20 by validation silhouette |
| metrics | internal: silhouette, Davies-Bouldin, Calinski-Harabasz; external: NMI, ARI, homogeneity, completeness, purity for both label views, plus shuffled-label check and UNK-free view |
| patterns | **skipped** (team decision). No pattern mining in this rebuild |

## Pre-registration

- Useful: binary NMI at least 0.05; 41-tag NMI at least 0.10; GRU at least 2 points above bigram on validation.
- Negative results are reported: baselines win, metrics below thresholds.
- E6 skipped: documented in the E6 note as an E2 decision, not a result.
- Test is touched once, after E3 to E6 are frozen. No choice changes after that.
- Scenarios A/B/C run after the pipeline is done and are labelled exploratory.
- Scenario D (random split, memo 2026-12-14) and Annex E (post-hoc cluster
  naming, memo 2026-12-15) were added through dated memos; see
  [`docs/en/scenarios.md`](../../en/scenarios.md) and [`docs/en/cluster-names.md`](../../en/cluster-names.md).

## Risks the report must name

- 68.2% of test events use templates absent from train; 82% of test alerts too. Without the UNK-free view the numbers look better than they are.
- One node contributes 43.7% of alerts. Any future pattern claim must say so.
- The NMI thresholds and the 30-event size are judgment, not measurement. Written down so they are never presented as evidence.
- Without E6, "which patterns precede alerts" stays unanswered. That is a stated limitation in the report, not a failure.

## Evidence

`reports/tables/e1_*`, `e2_split_candidates.csv`, `e2_vocab_coverage.csv`.
Number summary: `reports/tables/e1_findings.json`.

## Next

Done: the team approved the 15 rows, the file was frozen on 2026-12-09, and
E3 (preprocessing) implements this table with no extra parameters.
