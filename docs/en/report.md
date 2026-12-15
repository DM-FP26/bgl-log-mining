# Report - BGL log mining (EDA-driven rebuild)

Single source of numbers: [`reports/results.json`](../reports/results.json),
built by `scripts/e7_results.py` from stage tables. Stage notes:
`docs/notes/`. Decisions: [`docs/decisions/DECISION-LOG.md`](decisions/DECISION-LOG.md).

## Summary

The pipeline is complete: raw log → events → fixed windows → representation →
clusters → honest evaluation. EDA genuinely drove the parameters; the outcome
is not a flattering number but three documented negatives.

| item | value |
|---|---|
| dataset | BGL (Loghub), 4,747,963 lines, 348,460 alerts (7.34%), 215 days |
| published figures | match, 0.0000% difference |
| windows | 158,263 windows of 30 events, 8.81% positive |
| strongest validation model | bigram, top-1 0.8877 |
| GRU vs bigram | +0.84 points (bar +2.0) → **fails** |
| clusters vs labels (test) | binary NMI 0.034; tag NMI 0.073 (bars 0.05 / 0.10) → **fails** |
| pattern mining | **skipped** before test was touched |
| test evaluations | 1 (2026-12-13T21:27:52) |

## What the data said

| finding | number | design consequence |
|---|---|---|
| silent time | 96.5% of hours sit in gaps > 60 s; median inter-line gap 0.026 s | event windows, not time windows |
| source dominance | one node 43.7% of alerts; largest storm 152,183 alerts | clusters and patterns get dominated by one source |
| time dominance | June 2005 = 224,979 alerts | chronological split, per-period metrics |
| label vs severity | all alerts are `FATAL`/`FAILURE`, but only 40.7% of `FATAL` lines are alerts | severity is a baseline, not the label |
| vocabulary drift | 3,967 of 4,372 templates appear after day 30; test UNK 68.45% | chronological split plus UNK-free reporting |
| circular pre-alerts | 99.72% of alerts have an earlier alert within 60 s; mean 658 | E6 not viable |

## E4 - baselines and the sequence model

Validation next-event top-1:

| model | all | UNK-free | changed positions |
|---|---|---|---|
| majority_next | 0.0000 | 0.0000 | 0.0000 |
| repeat_last | 0.8680 | 0.8432 | 0.0000 |
| bigram | 0.8877 | 0.8650 | 0.2644 |
| GRU (epoch 7/15) | 0.8961 | 0.8762 | 0.3678 |
| GRU minus bigram | +0.0084 | +0.0112 | +0.1034 |

The pre-registered +0.02 bar on all positions was not met. The 10.3-point gain
on changed positions is real but was not the registered criterion, so it is a
secondary finding.

The GRU run was verified: `best.pt` was reloaded in our environment and
reproduced identical numbers on our validation data.

## E5 - clustering

Selected on validation: GRU embeddings, k=15 (silhouette 0.7562 versus
TF-IDF+SVD 0.6413 at k=17). A validation sensitivity check confirms the same
call by tag NMI (0.4826 versus 0.2306).

Test, once:

| aspect | value |
|---|---|
| silhouette / Davies-Bouldin / Calinski-Harabasz | 0.8685 / 1.019 / 9,993 |
| binary NMI / ARI | 0.0337 / -0.0732 |
| tag NMI / ARI (n=2,100) | 0.0731 / 0.0181 |
| shuffled-label sanity | NMI 0.0002 |
| dominant cluster | 68.6% of test windows, 95.1% of test alerts, 97.7% UNK |
| empty clusters on test | 6 of 15 |

Conclusion: the clusters are geometrically clean and not aligned with the
labels. Tag NMI falls from 0.4826 (validation) to 0.0731 (test) - that is the
drift effect, not an implementation bug.

## E6 - pattern mining

Skipped. The E1 viability gate failed (99.72% circular pre-alerts; only 968
storm-start alerts). Reason and evidence: `docs/notes/en/e6-patterns.md`.

## Limitations

- 68.45% of test events use templates absent from train.
- One node contributes 43.7% of alerts.
- k selection did not penalize empty clusters; 6 of 15 are empty on test.
- Silhouette is not directly comparable across feature spaces.
- The GRU run used a different environment than the pins (torch 2.11.0+cu128, py3.11.9).
- Precursor chains stay unanswered because E6 was skipped.

## Appendix - E2 scenario checks (exploratory)

Pre-registered in the decision log as scenario rows A/B/C and run after the
freeze; scenario D arrived later as a dated memo (the legal amendment path).
Everything in this appendix is exploratory: the official test split was never
read (scenario D's "test" is a random slice of official train+validation
windows), and none of these numbers changed the reported configuration. Tables: `reports/tables/e7_annex_a_windows.csv`,
`e7_annex_b_nodes.csv`, `e7_annex_c_masks.csv`, `e7_annex_d_*.csv`;
verdicts: `e7_annex_summary.json` and
`e7_annex_d_summary.json`. The annex scan reproduces the locked `windows_X`
exactly, so every comparison starts from the frozen pipeline.

**A - window size 20 / 30 / 60** (baselines + TF-IDF/SVD; the GRU was not
retrained):

| size | val windows | bigram top-1 | ranking | SVD best k | val silhouette |
|---|---|---|---|---|---|
| 20 | 36,125 | 0.8877 | bigram > repeat-last > majority | 19 | 0.6938 |
| 30 | 24,083 | 0.8877 | bigram > repeat-last > majority | 17 | 0.6413 |
| 60 | 12,041 | 0.8877 | bigram > repeat-last > majority | 18 | 0.6881 |

The size-30 row reproduces the locked validation numbers to the digit, so
the comparison is honest. The baseline ranking never changes: 30 was not a
knife-edge choice.

**B - storm node ablation** (windows dominated by the 43.7%-alert node
R30-M0-N9-C:J16-U01 removed from, or capped inside, the clustering fit;
evaluated on the full validation split):

| representation | variant | val binary NMI | val tag NMI | dominant cluster share | alert windows inside it |
|---|---|---|---|---|---|
| GRU k=15 | full | 0.0759 | 0.4826 | 35.5% | 0.0% |
| GRU k=15 | drop | 0.0778 | 0.5014 | 35.4% | 0.0% |
| GRU k=15 | cap | 0.0814 | 0.5617 | 35.4% | 0.0% |
| TF-IDF+SVD k=17 | full | 0.0845 | 0.2306 | 45.6% | 94.4% |
| TF-IDF+SVD k=17 | drop | 0.0912 | 0.5364 | 61.9% | 65.5% |
| TF-IDF+SVD k=17 | cap | 0.1065 | 0.4313 | 34.6% | 0.0% |

The "full" rows reproduce the frozen sensitivity table exactly. The storm
node dominates zero validation windows - its alerts are all in train - and
removing it from the fit raises validation NMI slightly for both
representations. On validation, the clustering picture is therefore not
carried by the storm. The test-split storm dominance (95.1% of test alerts
in the dominant cluster) stays a declared limitation; this annex neither
proves nor disproves it on test, because test was not read again.

**C - masks off** (exact messages instead of masked templates, same
vocab rule, same window size, same recipes, each representation at its own
validation-selected k):

| view | masked (locked) | exact messages |
|---|---|---|
| vocab size (train count >= 5) | 921 | 65,319 |
| validation UNK share | 19.44% | 70.55% |
| bigram top-1, all | 0.8877 | 0.8359 |
| bigram top-1, UNK-free | 0.8650 | 0.5218 |
| repeat-last top-1, all | 0.8680 | 0.8133 |
| SVD best k / val silhouette | 17 / 0.6413 | 7 / 0.7634 |
| validation binary NMI | 0.0845 | 0.0000 |

Masking helps. Exact messages explode the vocabulary 71x, push validation
UNK from 19% to 71%, cost 5.2 points of bigram top-1, and their clusters
carry zero binary-label alignment. The higher silhouette for exact
messages is not evidence of a better representation - silhouette is not
comparable across feature spaces (declared limitation), and NMI says the
exact-message clusters track nothing.

**D - random split diagnostic** (dated memo 2026-12-14; eligible windows:
the 134,776 official train+validation windows, official test untouched).
Same windows, same model configs, same masking, same k procedure - the only
change is that the split is random instead of chronological, so the "future"
no longer drifts away from the past. If drift is the villain, the negatives
must evaporate. They do, at matched k=15:

| view | official E5 (chronological test) | scenario D (random D_test, k=15) |
|---|---|---|
| UNK share of events | 68.45% | 0.21% |
| GRU tag NMI | 0.0731 | 0.7322 |
| GRU binary NMI | 0.0337 | 0.1427 |
| TF-IDF+SVD tag NMI | not evaluated on test | 0.1741 (k=16) |

At D's own selected k=20 the GRU reaches tag NMI 0.7521 and binary NMI
0.1489. Vocabulary was rebuilt from D_train only (1,816 ids). Conclusion,
per the memo: the representations were never broken - **the future was**.
Drift moves from "our best explanation" to "demonstrated cause". Caveats:
D is a random pre-test split and not a deployment estimate, it does not
override E5, and binary alignment stays weak (0.14) even without drift -
tag structure survives, the alert/non-alert signal mostly does not.

**E - post-hoc cluster naming** (interpretation layer: no refit, no
re-clustering, official test split not re-read - it names the already-computed
E5 profiles). Cluster ids are arbitrary per k-means run, so the official and
D cluster numbers are unrelated; the two maps are listed separately, never
row-paired. Full tables, mechanical drafts, and the LLM-assisted,
human-audited provenance: `docs/decisions/MEMO-2026-12-15-cluster-naming.md`.

| measure | official (chronological) | scenario D (shuffled) |
|---|---:|---:|
| empty clusters | 6 of 15 | 0 of 15 |
| largest cluster share | 68.6% of windows | 42.9% of windows |
| max cluster UNK share | 97.7% | 3.7% |
| clusters above 60% alert windows | 0 | 2 (92.3% and 95.8%) |

**Table E.1 — Official map (official embeddings, k=15)**
source: `reports/tables/e_annex_official_cluster_names.csv`

| Cluster | Windows | Alert Rate | UNK Share | Human Name | Rationale |
|---:|---:|---:|---:|---|---|
| 0 | 2,992 | 0.00% | 0.14% | **Kernel Muttering** | top templates are iar/dear register dumps and <EMPTY>; 0% alert windows |
| 1 | 0 | — | — | **Ghost Neighborhood** | empty on test (0 windows) |
| 2 | 0 | — | — | **Ghost Neighborhood** | empty on test (0 windows) |
| 3 | 2,047 | 2.88% | 12.47% | **Correctable-Hardware Noise** | CE sym + DDR 'detected and corrected' templates; 2.9% alert windows |
| 4 | 0 | — | — | **Ghost Neighborhood** | empty on test (0 windows) |
| 5 | 0 | — | — | **Ghost Neighborhood** | empty on test (0 windows) |
| 6 | 227 | 0.00% | 1.53% | **FPU Alignment Spam** | floating point alignment exceptions dominate; 0% alert windows |
| 7 | 666 | 10.06% | 3.83% | **Debugger Death** | ciod pollControlDescriptors 'debugger died' + <EMPTY>; 10.1% alert windows |
| 8 | 16,107 | 11.92% | 97.69% | **The Drift Blob** | 97.7% UNK events; rts 'kernel terminated' + future-vocabulary soup; 68.6% of test windows |
| 9 | 0 | — | — | **Ghost Neighborhood** | empty on test (0 windows) |
| 10 | 270 | 18.52% | 18.19% | **Node-Card Health Broadcast** | 'Node card status: no ALERTs are active' templates; 18.5% alert windows |
| 11 | 0 | — | — | **Ghost Neighborhood** | empty on test (0 windows) |
| 12 | 19 | 0.00% | 17.19% | **Planned Maintenance** | PrepareForService LinkCard shutdowns; 0% alerts; 19 windows |
| 13 | 1,157 | 0.35% | 0.11% | **Self-Healing Memory** | instruction cache parity + DDR errors 'detected and corrected'; 0.35% alerts |
| 14 | 2 | 0.00% | 5.00% | **Power Miscellany** | power module not accessible + Ido packet timeout; 2 windows |

**Table E.2 — Scenario-D map (`gru64_d_fixed`, k=15)**
source: `reports/tables/e_annex_scenarioD_cluster_names.csv`

| Cluster | Windows | Alert Window Rate | Dominant Tag (share) | Human Name | Rationale |
|---:|---:|---:|---|---|---|
| 0 | 1,000 | 6.60% | KERNRTSP (0.55) | **Kernel Response, Mixed** | KERNRTSP share 0.55, no majority; 6.6% alert windows |
| 1 | 8,672 | 0.81% | KERNDTLB (0.93) | **DTLB Error Background** | KERNDTLB share 0.93; 0.01% UNK; only 0.8% alert windows - the silent storm |
| 2 | 1,274 | 0.71% | APPSEV (1.00) | **App-Severity Events** | APPSSEV share 1.00; 0.7% alert windows |
| 3 | 1,738 | 0.00% | — | **Silent Background** | no alert tags; 0% alert windows; 1,738 windows |
| 4 | 1,193 | 3.60% | KERNMC (0.44) | **Machine-Check Haze** | KERNMC share 0.44, weak majority; 3.6% alert windows |
| 5 | 592 | 0.00% | — | **Silent Background** | no alert tags; 0% alert windows |
| 6 | 453 | 1.32% | APPUNAV (0.83) | **Service Unavailable** | APPUNAV share 0.83; 1.3% alert windows |
| 7 | 855 | 92.28% | KERNDTLB (1.00) | **DTLB Alert Storm** | KERNDTLB share 1.00; 92.3% of windows are alert windows |
| 8 | 822 | 0.97% | KERNTERM (0.75) | **Kernel Terminations** | KERNTERM share 0.75; 1.0% alert windows |
| 9 | 338 | 0.59% | KERNRTSP (0.50) | **Kernel Response, Quiet** | KERNRTSP share 0.50; 0.6% alert windows |
| 10 | 311 | 95.82% | KERNSTOR (1.00) | **Storage Alert Cluster** | KERNSTOR share 1.00; 95.8% alert windows |
| 11 | 1,177 | 17.42% | APPSEV (0.50) | **App-Severity Mixed** | APPSSEV share 0.50, no majority; 17.4% alert windows |
| 12 | 1,358 | 16.94% | KERNMNTF (0.57) | **Maintenance Notices** | KERNMNTF share 0.57; 16.9% alert windows |
| 13 | 304 | 18.42% | KERNSTOR (0.95) | **Storage Warnings** | KERNSTOR share 0.95; 18.4% alert windows |
| 14 | 130 | 19.23% | APPREAD (0.96) | **Read Errors** | APPREAD share 0.96; 19.2% alert windows |

The official names tell the limitation story directly: one **Drift Blob**
(97.7% unseen vocabulary), **Ghost Neighborhoods** (6 empty), and background
genres (**Kernel Muttering**, **FPU Alignment Spam**, **Self-Healing
Memory**, **Debugger Death**, **Node-Card Health Broadcast**, **Planned
Maintenance**, **Power Miscellany**). The D map at the same k names the
failure types the machine itself uses: **DTLB Error Background** and its
screaming twin **DTLB Alert Storm** (92.3% alert windows), **Storage Alert
Cluster** (95.8%), **Kernel Terminations**, **Service Unavailable**, **Read
Errors**, **Maintenance Notices**. Same algorithm, same k - only the future
moved.

## Reproduction

```bash
python scripts/e0_setup.py --force
python scripts/e1_eda.py all --force
python scripts/e2_decision_support.py
python scripts/e3_preprocess.py --force
python scripts/e4_baselines.py --force
python scripts/e4_train_gru.py --device cuda --epochs 15
python scripts/e5_cluster.py
python scripts/e5_sensitivity.py
python scripts/e7_annex_scenarios.py
python scripts/e7_annex_d_random_split.py
python scripts/e7_annex_e_cluster_naming.py
python scripts/e7_results.py --force
python -m pytest tests/ -q
```

Raw data is never committed; see `data/raw/README.md` for the Loghub source and
the Oliner-Stearley citation.
