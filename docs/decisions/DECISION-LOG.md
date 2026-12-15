# Decision log

Status: **locked 2026-12-09**. Later changes are appended as dated memos,
never edited in place. Row 15 (pattern mining) was set to skip by the team.

Evidence must name a file under `reports/`. Rows marked *(recommended)* are the
executor's proposal, not a decision.

Evidence tables used here:

- `reports/tables/e1_01_daily_volume.csv`, `e1_02_dirty_data.csv`,
  `e1_03_alert_tags.csv`, `e1_03_level_vs_alert.csv`, `e1_04_burstiness.csv`,
  `e1_05_alert_*.csv`, `e1_06_top_templates.csv`, `e1_07_drift.csv`,
  `e1_08_window_evidence.csv`, `e1_09_prealert_overlap.csv`,
  `e1_10_pattern_viability.csv`, `e1_findings.json`
- `reports/tables/e2_split_candidates.csv`, `e2_vocab_coverage.csv`

## Locked decisions

| # | Decision | Options considered | Evidence (EDA artifact) | Choice | Risk |
|---|---|---|---|---|---|
| 1 | parser and cleaning | fixed field positions; structural type-token detection; drop all irregular lines | `e1_02_dirty_data.csv`: 10 unparseable continuations, 306 lines without node-repeat, 8 garbled repeats, 314 node `-`, 34,470 empty messages | structural detection of the type/component/level triple; drop the 10 continuation lines and record them; keep empty messages as a real `<EMPTY>` message *(recommended)* | a rare structural variant could be misparsed; parser tests cover the four observed shapes |
| 2 | masks | none; numbers only; numbers + hex + MAC + IP + node; aggressive lowercase/strip | `e1_06_top_templates.csv`, `e1_02_dirty_data.csv`: 358,352 unique messages to 4,372 templates (82x), 73.8% of lines change under masking | numbers, hex, MAC, IP and node ids to placeholders; collapse whitespace; keep case and words *(recommended)* | masks may erase discriminating counts (e.g. "62500 exceptions"); measured by template stability across periods, and message length is kept |
| 3 | template method | Drain3; deterministic mask + hash dictionary; exact messages | `e1_06_top_templates.csv` (82x), `e1_07_drift.csv` (new templates per week) | deterministic mask + dictionary, fitted on train only; no Drain3, no state file *(recommended)* | granularity may be too fine; report templates per period and the 20 largest |
| 4 | window size | 10 / 20 / 30 / 60 / 120 / 240 events | `e1_08_window_evidence.csv`: windows containing an alert 8.2% to 11.7%; mixed-label windows 1.5% to 6.1%; all-alert 6.7% to 5.6% | 30 events as primary; 20 and 60 as validation-only ablations *(recommended)* | 91% negative windows; larger sizes blur the label, smaller sizes starve the sequence model |
| 5 | window step | non-overlapping (step = size); 50% overlap; step 1 | `e1_08_window_evidence.csv`: overlap doubles window count without changing composition; 158,265 windows at size 30 | step = size for train/validation/test datasets; 50% overlap only as train augmentation *(recommended)* | fewer windows; 158k is still ample, and overlap would duplicate rows across a split boundary |
| 6 | split and gap | random; chronological 70/15/15 snapped to a quiet gap; chronological by calendar month | `e2_split_candidates.csv`; `e1_07_drift.csv` (90.7% of templates appear after day 30); `e1_01_daily_volume.csv` (gaps) | chronological: train 2005-06-03 to 2005-09-02, validation to 2005-11-05, test to 2006-01-04; boundaries snapped to a gap of at least 1 hour; 3,320,804 / 722,517 / 704,632 events *(recommended)* | test is a different storm regime (68.2% unseen templates); report per-period metrics |
| 7 | vocabulary policy | all train templates; minimum train count 1 / 5 / 10 / 20; separate rare bucket | `e2_vocab_coverage.csv`: 920 templates at minimum count 5; 442 at 20; val mapped to UNK 19.4%, test 68.5% | templates with at least 5 train occurrences (920 ids) plus one UNK id; vocabulary fitted on train only; no label-based inclusion *(recommended)* | alert types with fewer than 5 train occurrences become UNK; their count is reported |
| 8 | unseen-event policy | one UNK id; drop the line; bucket by component | `e2_vocab_coverage.csv`: 16.7% val and 68.2% test events are templates never seen in train; 945 late templates; 82% of test alerts use them | single UNK id; report UNK share per split; every external metric also reported on the UNK-free view *(recommended)* | UNK dominates test; a single number would hide it, so both views are mandatory |
| 9 | label definition | binary alert; 41 tags; severity `FATAL` as proxy | `e1_03_alert_tags.csv`, `e1_03_level_vs_alert.csv`: 348,460 alerts (7.34%), 41 tags, top five 92%, only 40.7% of `FATAL` lines are alerts | binary alert as the primary target; 41-tag analysis as secondary; severity proxy only as a baseline *(recommended)* | binary loses tag information; both are reported, never mixed |
| 10 | model family | baselines only; bigram; GRU; LSTM | `e1_04_burstiness.csv` (order inside bursts), `e1_08_window_evidence.csv`, `e2_vocab_coverage.csv` | majority, repeat-last and bigram baselines, then a GRU (embedding 32, hidden 64, one layer); trained on train, selected on validation *(recommended)* | GRU may not beat bigram; that is reported as a negative result, not tuned away |
| 11 | clustering representation | TF-IDF + SVD(64) of templates; GRU window embeddings; raw bag-of-events | `e1_06_top_templates.csv` (4,372 templates), `e1_07_drift.csv` | TF-IDF + SVD(64) as primary; GRU embeddings as the pre-registered comparison; the final one chosen on validation before test *(recommended)* | SVD may blur rare alert types; both views are reported |
| 12 | clustering algorithm and k | KMeans k in 2..20; HDBSCAN; agglomerative | no E1 artifact: cluster structure was not measured, so this row quotes a procedure, not evidence | KMeans; scaler and clustering fitted on train; k chosen by validation silhouette in 2..20, ties broken toward smaller k *(recommended)* | k is not EDA-supported; the selection rule is pre-registered so the choice cannot be blamed on test |
| 13 | internal metrics | silhouette; Davies-Bouldin; Calinski-Harabasz | same as row 12 | all three, on train for fitting and once on test | internal metrics do not imply useful clusters; always paired with row 14 |
| 14 | external metrics | NMI, ARI, homogeneity, completeness, purity against binary alert and against 41 tags | `e1_03_alert_tags.csv`, `e1_05_alert_*.csv` | all five, for both label views, plus a shuffled-label sanity check and the UNK-free view *(recommended)* | tag-level NMI is noisy for rare tags; report support per tag |
| 15 | pattern mining: yes/no | skip; full corpus; storm-start alerts only with controls | `e1_04_burstiness.csv` (968 bursts at a 60 s gap), `e1_09_prealert_overlap.csv` (99.7% of alerts have an earlier alert within 60 s), `e1_10_pattern_viability.csv` | **skip** (team decision). No pattern mining in this rebuild; E6 documents the reason | we lose the pattern angle entirely, and any "patterns precede alerts" claim is left unanswered; recorded as a decision, not a failure |

## Pre-registration (before the first test run)

Written now, before any model or cluster touches test. Seeded with 42.

**Useful result:**

- clustering: binary-alert NMI at least 0.05, and 41-tag NMI at least 0.10, on test.
- sequence model: top-1 at least 2 percentage points above the bigram baseline on validation.

**Negative result, reported as such:**

- every baseline beating the sequence model;
- any external metric below the thresholds above;
- E6 skipped: documented in the E6 note as a decision from E2, not a result.

**Test discipline:**

- test is the Nov 5 to Jan 4 split; it is touched once, after E3 to E6 are frozen;
- no choice, threshold, k, or name is changed after that run;
- validation is the only place where choices are compared.

**Scenario experiments (after the pipeline is frozen, labelled exploratory):**

| scenario | what changes | what it answers |
|---|---|---|
| A | window 20 vs 30 vs 60 events | does size change the baseline ranking |
| B | with vs without node stratification | is the single-node burst driving everything |
| C | masks on vs off (exact messages) | does masking help or hide signal |

These run in E7, after the pipeline is frozen. They are exploratory: they
never choose the reported configuration, and any test number they produce is
an appendix, not evidence for E2-E5 decisions.

## Amendments

Dated memos only. Locked rows above are never edited.

- **2026-12-14 - Scenario D: random-split diagnostic (exploratory).** Splits
  only the 134,776 official train+validation windows randomly 70/15/15;
  official test not read. Evidence summary:
  `reports/tables/e7_annex_d_summary.json`, `e7_annex_d_*.csv`,
  `reports/results.json` → `exploratory_annex.D_random_split`. Memo:
  `docs/decisions/MEMO-2026-12-14-scenario-d-random-split-diagnostic.md`.
  Card: `docs/scenarios.md`. Does not override E5 or change reported config.
- **2026-12-15 - Annex E: post-hoc cluster naming (exploratory).**
  Interpretation layer over already-computed E5 and Scenario D profiles; no
  refit, no re-clustering, official test not re-read, no new metric. Names
  are LLM-assisted and human-audited, not ground-truth labels, and are never
  used for training/selection/evaluation. Evidence:
  `reports/tables/e_annex_official_cluster_names.csv`,
  `e_annex_scenarioD_cluster_names.csv`, `e_annex_e_summary.json`,
  `reports/results.json` → `exploratory_annex.E_cluster_naming`. Memo:
  `docs/decisions/MEMO-2026-12-15-cluster-naming.md`. Doc:
  `docs/cluster-names.md`.
