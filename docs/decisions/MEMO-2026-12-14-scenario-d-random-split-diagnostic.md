# MEMO 2026-12-14 - Scenario D: random-window split diagnostic (exploratory annex)

Status: **exploratory diagnostic annex**. This is not an official E5 result.

## Required statements

- Scenario D is **exploratory** and is recorded as an annex/memo, not a change to frozen decisions.
- The **official locked test split was not read or used**; only official train+validation windows were eligible.
- Official `reports/results.json`, `docs/decisions/DECISION-LOG.md`, `reports/tables/e5_test_lock.json`, and official E5 tables are **unchanged**.
- Scenario D **does not override E5** and is not a deployment performance claim.

## Question

If the strict chronological future gap is removed by shuffling 30-event window objects from official train+validation and splitting them randomly 70/15/15, do TF-IDF+SVD and GRU embeddings produce clusters that align better with alert labels? This isolates temporal vocabulary drift/OOD templates vs a representation/label failure.

## Data, split, and leakage guard

- Eligible windows: 134,776 official train+validation windows (official train 110,693 + official validation 24,083); official test windows/labels untouched.
- Shuffle rule: shuffle whole 30-event window objects only; event order inside each window is preserved. Raw lines/events were never shuffled.
- Seed: 42. Split: D_train 94,343 / D_val 20,216 / D_test 20,217 windows (shuffle all official train+validation window objects with seed 42; D_train=floor(0.70*n), D_val=floor(0.15*n), D_test=remainder; window-internal event order preserved).
- Reconstruction check: pre-test scan reproduces the locked E3 train+validation windows exactly (134,776 rows); test rows read: 0.
- Vocabulary rebuilt from D_train only with frozen masking and min_count=5: 1,816 ids (1,815 kept templates + UNK); D_train templates before threshold: 3,758.

## UNK diagnostics (Scenario D)

| split | windows | events | UNK event share | windows with any UNK | windows mostly UNK |
|---|---:|---:|---:|---:|---:|
| D_train | 94,343 | 2,830,290 | 0.13% | 0.31% | 0.12% |
| D_val | 20,216 | 606,480 | 0.16% | 0.39% | 0.14% |
| D_test | 20,217 | 606,510 | 0.21% | 0.44% | 0.19% |

Mostly-UNK rule: > 50% of the 30 events are UNK (strictly more than 15 events).
Official E5 chronological test UNK event share for reference: 68.45%. Scenario D D_test UNK event share is 0.21% (drop +68.24 percentage points).

## Method summary

- TF-IDF+SVD: TF-IDF fitted on D_train, SVD 64 components (matching E5), vectors as window embeddings.
- GRU: same frozen E4 configuration (embedding 32, hidden 64, 1 layer, 15 epochs, batch 256, lr 1e-3, seed 42), trained on D_train only, best epoch selected by D_val all-position next-event top-1; embeddings are the mean GRU hidden state over the 30-event window (same E5 rule).
- GRU run: device `cuda`, best epoch 14, D_val next-event metrics `{'all': 0.9583, 'unk_free': 0.9584, 'change': 0.7313}`.
- Clustering: StandardScaler + KMeans on D_train only; k=2..20; k per representation selected by D_val silhouette (ties to smaller k).
- **Selection difference from official E5:** official E5 selected the representation by validation silhouette alone. Scenario D is diagnostic and selects the primary representation by **D_val tag NMI** (secondary: D_val binary NMI, ARI, silhouette, UNK share) after each representation's k is selected by D_val silhouette. Both representations are reported regardless.
- Each selected configuration was evaluated on D_test once; D_test is random pre-test data, not the official locked test.

## Required summary table (D-selected configurations)

| representation | selected k | D_val tag NMI | D_test tag NMI | D_test binary NMI | D_test UNK share | interpretation |
|---|---:|---:|---:|---:|---:|---|
| tfidf_svd64 | 16 | 0.1845 | 0.1741 | 0.1121 | 0.21% D_test events | secondary; weaker tag alignment than GRU, but also above official test under shared vocabulary; bag-of-template signal is less stable than GRU |
| gru64 | 20 | 0.7653 | 0.7521 | 0.1489 | 0.21% D_test events | primary by D_val tag NMI; tag alignment jumps when vocabulary is shared (supports drift/OOD failure); GRU order-aware embeddings help |

### Optional Scenario D-fixed (GRU, k=15)

| configuration | k | D_val tag NMI | D_test tag NMI | D_test binary NMI | D_test UNK event share |
|---|---:|---:|---:|---:|---:|
| D-fixed GRU | 15 | 0.7461 | 0.7322 | 0.1427 | 0.21% |
| D-selected GRU | 20 | 0.7653 | 0.7521 | 0.1489 | 0.21% |
| D-selected TF-IDF+SVD | 16 | 0.1845 | 0.1741 | 0.1121 | 0.21% |

## Comparison with official E5 (read-only references)

| setting | split | tag NMI | binary NMI | UNK share |
|---|---|---:|---:|---:|
| official E5 GRU | chronological test | 0.0731 | 0.0337 | 68.45% test events UNK |
| Scenario D GRU | random D_test | 0.7521 | 0.1489 | 0.21% D_test events UNK |
| official E5 TF-IDF+SVD | chronological validation reference (k=17; official E5 did not test this representation) | 0.2306 | 0.0845 | 19.44% validation events UNK |
| Scenario D TF-IDF+SVD | random D_test | 0.1741 | 0.1121 | 0.21% D_test events UNK |

For additional context, official E5 GRU validation sensitivity: tag NMI 0.4826, binary NMI 0.0759, UNK share 19.44% validation events (k=15).

**Do not read this table as Scenario D beating official test:** it is a different split and a different question (random pre-test windows vs chronological future).

## D_val selection details

| representation | selected k | D_val silhouette | D_val binary NMI | D_val tag NMI | D_val ARI (binary) | D_val empty clusters |
|---|---:|---:|---:|---:|---:|---:|
| tfidf_svd64 | 16 | 0.5545 | 0.1149 | 0.1845 | 0.0356 | 0 |
| gru64 | 20 | 0.7561 | 0.1551 | 0.7653 | 0.0840 | 0 |

Primary representation by D_val tag NMI: **gru64** (D_val tag NMI 0.7653 vs 0.1845 for the other representation).

## D_test alignment and drift diagnostics (D-selected)

| representation | tag NMI | tag ARI | tag windows | binary NMI | binary ARI | dominant cluster windows | dominant alert-window share | dominant alert-event share | dominant UNK share | empty clusters |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| tfidf_svd64 | 0.1741 | 0.0512 | 1,807 | 0.1121 | 0.0352 | 0.4293 (8,679) | 0.0371 | 0.0018 | 0.00% | 0 |
| gru64 | 0.7521 | 0.8344 | 1,807 | 0.1489 | 0.0838 | 0.4289 (8,671) | 0.0387 | 0.0019 | 0.01% | 0 |

Sanity checks (D_test, D-selected):

| representation | random-label binary NMI | random-label tag NMI | majority-cluster binary purity | majority-cluster tag purity |
|---|---:|---:|---:|---:|
| tfidf_svd64 | 0.0004 | 0.0159 | 0.9106 | 0.4732 |
| gru64 | 0.0003 | 0.0291 | 0.9106 | 0.4732 |

Majority-cluster baseline: constant assignment gives NMI 0 and purity equal to the majority class share (constant cluster assignment (all windows assigned to one cluster)).
Per-cluster sizes, alert rates, dominant tags, and UNK shares are in `reports/tables/e7_annex_d_clusters.csv`; selected-model cluster size distributions are also in `reports/tables/e7_annex_d_models.csv`.

## Interpretation

Rule evaluation:
- UNK dropped a lot: **True** (+68.24 percentage points; rule: official test UNK share - Scenario D D_test UNK share >= 25 percentage points OR D_test UNK share <= 25%).
- D_test tag NMI much higher than official E5: **True** (primary D_test tag NMI >= 0.10 (pre-registered tag bar) AND >= 2x official E5 GRU test tag NMI).
- Representation gap (abs): 0.5780; similar: **False**.

Applicable conclusions:

- The main failure mode is temporal vocabulary drift / OOD templates. The representations can align with labels when the test data shares the training vocabulary.
- Order-aware GRU embeddings help when vocabulary drift is reduced.

Caveats:
- Scenario D is a random pre-test split; it breaks chronological evaluation and mixes regimes from official train and validation. It does not estimate future deployment performance.
- D_test is not the official locked test; official test was not touched.
- Binary alignment and tag alignment can diverge: high tag NMI does not imply high binary alert NMI.
- k is still selected by D_val silhouette (per representation), matching the official procedure; only the representation comparison changes to D_val tag NMI because this is a diagnostic.

## Outputs

- `scripts/e7_annex_d_random_split.py`
- `reports/tables/e7_annex_d_summary.json`
- `reports/tables/e7_annex_d_splits.csv`
- `reports/tables/e7_annex_d_unk.csv`
- `reports/tables/e7_annex_d_ksearch.csv`
- `reports/tables/e7_annex_d_models.csv`
- `reports/tables/e7_annex_d_clusters.csv`
- `docs/decisions/MEMO-2026-12-14-scenario-d-random-split-diagnostic.md`

## Reproduction

```bash
python scripts/e7_annex_d_random_split.py
```

Official `results.json`, `DECISION-LOG.md`, and E5 test lock were not modified. Scenario D is exploratory and does not override E5.
