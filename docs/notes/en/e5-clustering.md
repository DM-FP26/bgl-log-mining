# E5 - Clustering

Status: done. Result: **negative** against the external pre-registration.
Date: 2026-12-13
Branch: `eda-driven`

## Goal

**Core project question:** can 30-event windows be grouped into meaningful
clusters? Group with the representation chosen on validation, then judge once
on test whether the groups mean anything against the labels.

## Method (decision rows 11-14)

- Candidate representations: TF-IDF + SVD(64) fitted on train in E4, and GRU
  embeddings from the E4 checkpoint.
- Scaler and KMeans fitted on a random 200,000-window train sample (seed 42).
  A sample, not all of train, because of memory limits; recorded.
- k chosen over 2..20 by validation silhouette, ties to the smaller k.
- Representation chosen by validation silhouette too.
- Test computed once. Lock: `reports/tables/e5_test_lock.json`
  (2026-12-13T21:27:52).

## Selection

| representation | k | validation silhouette | populated on validation |
|---|---|---|---|
| TF-IDF + SVD(64) | 17 | 0.6413 | 7 |
| **GRU embeddings** | **15** | **0.7562** | 9 |

Chosen: **GRU embeddings, k=15**.

Silhouette is not strictly comparable across feature spaces, so a
validation-only sensitivity check was run (test untouched):

| representation | silhouette | binary NMI | tag NMI | tag n |
|---|---|---|---|---|
| TF-IDF + SVD(64) | 0.4437 | 0.0845 | 0.2306 | 1,706 |
| GRU embeddings | 0.7562 | 0.0759 | 0.4826 | 1,706 |

GRU wins on silhouette and tag NMI; SVD narrowly wins binary NMI. The
silhouette rule stays because that is what was pre-registered.

## Test results (once)

Internal:

| metric | value |
|---|---|
| silhouette | 0.8685 |
| Davies-Bouldin | 1.019 |
| Calinski-Harabasz | 9,993.1 |

External:

| label | NMI | ARI | homogeneity | completeness | purity | n |
|---|---|---|---|---|---|---|
| binary alert | 0.0337 | -0.0732 | 0.0775 | 0.0215 | 0.9106 | 23,487 |
| 41 tags | 0.0731 | 0.0181 | 0.0459 | 0.1807 | 0.6052 | 2,100 |

Pre-registered bars: binary NMI at least 0.05 and tag NMI at least 0.10.
Observed: **0.0337** and **0.0731**. Both fail. Clustering does **not** produce
enough semantic structure.

Shuffled-label check: NMI 0.0002, so the test numbers are not an artifact.

UNK-free view:

| label | NMI | ARI | n |
|---|---|---|---|
| binary | 0.1313 | 0.0568 | 6,306 |
| tag | 0.7563 | 0.9096 | 239 |

The tag number rests on 239 windows and is reported as a hint, not a result.

## Validation to test gap

Tag NMI drops from 0.4826 (validation) to 0.0731 (test). Same cause as E1.7:
test is 68.45% UNK with new storms absent from train. Clusters fitted on
June-September do not recognize the November-January regime.

## Coverage and profiles

- One cluster holds 16,107 windows (68.6% of test) and **95.1% of all test
  alerts**; 97.7% of it is UNK. That is the storm, not a "kind of window".
- 6 of 15 clusters are empty on test. k=15 was chosen by silhouette without a
  populated-cluster constraint, so the effective k is smaller.
- Other populated clusters: benign counters (`iar`, `CE sym`, instruction
  cache), `APPSEV`/`KERNMC`, and `ciod`/socket errors.
- Cluster naming was added later as a post-hoc interpretation layer in
  Annex E (mechanical draft, LLM-assisted names, human-audited; no refit, no
  re-clustering, official test not re-read). Those names are not ground truth
  and are not used for evaluation; see
  [`docs/en/cluster-names.md`](../../en/cluster-names.md). Profiles exist first.

## Limitations to state in the report

- Silhouette is not directly comparable across feature spaces; the
  representation choice depends on that convention.
- k selection did not penalize empty clusters. Fixing that after seeing test
  would break the test-once rule, so it was not done.
- Extreme imbalance: one cluster absorbs almost all alerts.
- 68.45% of test events are UNK.

## Outputs

- `reports/tables/e5_selection.csv`, `e5_validation_sensitivity.csv`
- `e5_metrics.json`, `e5_coverage.csv`, `e5_cluster_profiles.csv`
- `e5_test_lock.json`

## Next

E7: report and `results.json` as the single source of numbers, including three
negative results (GRU below bar, clustering below bar, pattern mining skipped).
