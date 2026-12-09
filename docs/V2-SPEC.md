# EDA-driven rebuild — execution spec

Status: draft for the executor. No implementation has been written on this branch.
Branch: `eda-driven` (orphan). Reference branch: `real-dev` (frozen, read-only).

## 0. What this is

A from-zero rebuild of the BGL log-mining project. The destination is fixed; the path is not.

Fixed destination:
- raw BGL log → parsed events → fixed-length event sequences → learned embeddings → clusters → patterns preceding alerts → honest evaluation and report.

What changes from the old repo:
- every preprocessing and modeling parameter must be justified by evidence produced in the EDA stage;
- no old result, table, figure, note, or artifact is an input;
- the old repo is a reference only after the decision lock, and even then only to compare, not to copy.

The old repo was spec-driven. This one is EDA-driven: the data chooses the parameters, and the decision log records why.

## 1. Ground rules

1. **No old numbers.** Do not read `real-dev` results, tables, figures, or notes during EDA or decision making. Do not copy a parameter because the old repo used it.
2. **No modeling before the decision lock.** EDA produces evidence; E2 turns evidence into decisions; only then does preprocessing/modeling start.
3. **No test or validation fitting.** Scalers, vocabularies, templates, clusters, thresholds: fit on train only. Test is touched once, after the pipeline is frozen.
4. **No test tuning.** If a choice is made after seeing test metrics, it is invalid. Pre-register success criteria before the first test run.
5. **Every decision cites an artifact.** A parameter is allowed only if a named EDA table or figure supports it.
6. **Negative results are reported.** Weak recall, drift, unusable labels, and abandoned branches stay in the report.
7. **Reproducibility.** Fixed seed, idempotent scripts, a `--sample` fast path, no manual edits to results.
8. **One commit per stage.** Stage name in the commit subject. Keep the branch linear.
9. **Notes exist in Indonesian and English.** Code, comments and commit messages are English.
10. **The human owns decisions.** The executor implements; the team signs the decision lock.

## 2. Workspace

- Branch: `eda-driven`, orphan. `real-dev` is untouched.
- Carried over: `data/raw/BGL.log` (git-ignored), environment files, license/readme skeleton.
- Not carried over: pipeline code, configs, artifacts, reports, notes, old results.
- Suggested layout (names may change, but keep the roles separate):

| Path | Role |
|---|---|
| `src/` | reusable package |
| `scripts/` | one entry point per stage |
| `configs/` | parameters, no hard-coded paths |
| `data/raw`, `data/interim`, `data/processed` | data, never committed except small fixtures |
| `artifacts/` | models, vocabularies, cluster objects |
| `reports/tables`, `reports/figures` | EDA and result outputs |
| `docs/decisions/` | one decision memo per stage |
| `docs/notes/`, `docs/notes/en/` | bilingual stage notes |
| `tests/` | parsing, windows, leakage, schema, smoke |

## 3. E0 — Setup

Goal: prove the data and environment are trustworthy before any analysis.

- Verify the BGL log: SHA-256, line count, alert count. Compare with the published figures; stop if the difference is above 1%.
- Confirm timestamps, file encoding, and that the file is read in order.
- Create an empty results contract and an empty decision log.
- Fix the seed and document the environment.

Gate: dataset counts match; no analysis yet.

## 4. E1 — EDA (the core stage)

This is the stage the whole rebuild depends on. EDA here means: measure the data to decide the pipeline. It is not a decoration before modeling.

For each analysis below, produce:
- a table or figure under `reports/`;
- a short finding with numbers;
- the decision(s) it could force.

| # | Analysis | Question | Decision it feeds |
|---|---|---|---|
| 1 | Time coverage and order | Is the stream chronological? Where are gaps? How many days? | split, window feasibility, drift checks |
| 2 | Field anatomy and dirty data | Which fields are missing or malformed? How many empty messages, duplicates, junk values? | parser, cleaning, `<EMPTY>` policy |
| 3 | Label anatomy | What exactly is an alert? Is severity the same as the label? How many tags, how rare? | label definition, metric choice |
| 4 | Burstiness | Do alerts arrive in bursts? What gap defines a burst? How much alert traffic is inside bursts? | window/label rule, pre-alert design |
| 5 | Time/source composition | Are alerts concentrated in months, nodes, or components? | split sanity, control design, confound checks |
| 6 | Message variability | How long and how unique are messages? What patterns would masks need to absorb? | masks, template method |
| 7 | Drift reconnaissance | How many message types appear for the first time after the early period? How does novelty change over time? | vocabulary policy, unseen-event policy, split warning |
| 8 | Window evidence | At candidate sizes/steps, how much do windows overlap? How often do they cross alert boundaries? | window size, step, gap, label rule |
| 9 | Pre-alert/control reconnaissance | How close are alert lines to candidate pre-alert windows? How many candidate windows contain earlier alerts? | pre-alert definition, control definition |
| 10 | Pattern viability | What support/confidence is realistic given base rates and co-occurrence? | whether pattern mining proceeds |

Rules for E1:
- Use raw or lightly sampled text. Do not commit final templates yet; a throwaway inspection script is fine.
- Prefer many small, named outputs over one giant notebook.
- Record failed hypotheses and dead ends.
- Timebox E1: stop when the decisions are supportable, not when everything is explored.
- Do not open the old repo's results until E2 is locked.

Gate: a reviewer can answer "why this parameter?" from an EDA artifact, for every row of E2.

## 5. E2 — Decision lock

Turn E1 into a signed table. No preprocessing or modeling starts before this is complete.

| Decision | Options considered | Evidence (EDA artifact) | Choice | Risk |
|---|---|---|---|---|
| parser and cleaning | | | | |
| masks | | | | |
| template method | | | | |
| window size | | | | |
| window step | | | | |
| split and gap | | | | |
| vocabulary policy | | | | |
| unseen-event policy | | | | |
| label definition | | | | |
| model family | | | | |
| clustering representation | | | | |
| clustering algorithm and k | | | | |
| internal metrics | | | | |
| external metrics | | | | |
| pattern mining: yes/no | | | | |

Also pre-register, in writing, before any test run:
- what counts as a useful result (for example, a minimum alert-tag NMI, a minimum recall for patterns);
- what would count as a negative result and be reported as such;
- which test split is used and that it is touched once.

The team signs the table. Changes after this point require a new dated memo, not an edit.

## 6. E3 — Preprocessing

Implement E2 exactly. Do not add a parameter that is not in the table.

Acceptance:
- parser handles the missing field and empty messages;
- masking reproduces the agreed template count within a stated tolerance;
- window count and split sizes are reproducible;
- no line is shared across train/validation/test (gap respected);
- vocabulary is built from train only; unseen events are handled as decided.

Tests: parsing edge cases, masking, template stability, window count, split leakage, vocabulary policy.

## 7. E4 — Representations and baselines

Baselines first, model second.

- Majority / repeat-last / bigram baselines.
- Count representations (bag-of-events, TF-IDF/SVD).
- Sequence model only if E2 justified one; train on train, select on validation.
- Report top-1 on all windows, on windows without unseen events, and on positions where the event changes.

Gate: a baseline table exists and the model's value (or lack of it) is visible before clustering.

## 8. E5 — Clustering

- Fit scalers and clustering on train; choose k on validation; evaluate on test once.
- Report internal metrics (silhouette, Davies–Bouldin, Calinski–Harabasz) and external metrics against labels (NMI, ARI, homogeneity, completeness, purity) for both binary alert and alert tag.
- Include a shuffled-label sanity check and an UNK-free view.
- Report cluster coverage: how much alert traffic each cluster captures.
- Build cluster profiles; name clusters only after profiles exist.
- Do not tune k, thresholds, or names on test.

Gate: metrics, profiles, and an honest limitations paragraph.

## 9. E6 — Pattern mining (conditional)

Proceed only if E1's viability check passed and E5 leaves a question worth asking. Otherwise document why it is skipped.

If it proceeds:
- pre-register support/confidence/lift and the maximum pattern length;
- use time-matched controls, not uniform controls alone;
- report recall and temporal hold-out stability, not only confidence and lift;
- cap lift by the control design and say so;
- drop circular pre-alert windows that already contain earlier alert lines.

Gate: patterns, controls, recall, and stability table.

## 10. E7 — Delivery

- `reports/results.json` is the single source of truth; every number in notes, report, deck, and app comes from it.
- Bilingual notes per stage.
- Decision memos and a final decision log.
- Reproducible commands for every output.
- If an app or deck is built, it reads the result files; no hand-typed numbers.

## 11. Definition of done per stage

A stage is done when:
- its outputs exist and are reproducible;
- its acceptance checks pass;
- its note exists in both languages;
- its decisions are in the log with evidence;
- it has one commit on `eda-driven`.

## 12. What invalidates the rebuild

- Writing EDA after the decisions.
- Copying a number or parameter from `real-dev`.
- Tuning anything on test.
- Reporting confidence/lift without recall and controls.
- Hiding a negative result or an abandoned branch.
- Claiming the EDA drove a decision it did not drive.

## 13. First actions

1. E0: verify the log and environment.
2. E1: run the ten analyses, in order, and write the findings.
3. E2: fill and sign the decision table.
4. Only then start E3.

Do not open the old repo's results before E2 is locked.
