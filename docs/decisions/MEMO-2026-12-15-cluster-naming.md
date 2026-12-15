# MEMO 2026-12-15 - Annex E: post-hoc cluster naming (exploratory)

Status: **exploratory interpretation layer**. Not a new result, not a stage.
Names are post-hoc descriptions; they are never ground-truth labels and are
never fed back into training or selection.

## Constraints honoured

- No refitting, no re-clustering, no metric changes; only committed tables read.
- The official locked test split was not re-read; naming uses the already
  computed official cluster profiles (`e5_cluster_profiles.csv`).
- `reports/results.json` official sections, `DECISION-LOG.md`, and the E5 test
  lock are untouched by this script.
- Provenance: draft names from the mechanical hierarchy in the annex brief;
  human names LLM-assisted and human-audited before commit.
- Deviation, documented: official profiles do not persist a dominant-tag
  share, so the '>60% tag' rule runs only on the Scenario D table.

Cluster ids are **not** comparable between the two maps: k-means labels are
arbitrary per run, so official cluster N and D cluster N are unrelated
neighborhoods. The maps are therefore listed separately.

## Official chronological map (E5 test, k=15)

| cluster | windows | alert rate | UNK% | draft name | human name |
|---|---:|---:|---:|---|---|
| 0 | 2,992 | 0.0% | 0.1% | Background Noise | Kernel Muttering |
| 1 | 0 | - | - | Empty on test | Ghost Neighborhood |
| 2 | 0 | - | - | Empty on test | Ghost Neighborhood |
| 3 | 2,047 | 2.9% | 12.5% | APPSEV Cluster | Correctable-Hardware Noise |
| 4 | 0 | - | - | Empty on test | Ghost Neighborhood |
| 5 | 0 | - | - | Empty on test | Ghost Neighborhood |
| 6 | 227 | 0.0% | 1.5% | Background Noise | FPU Alignment Spam |
| 7 | 666 | 10.1% | 3.8% | APPSEV Cluster | Debugger Death |
| 8 | 16,107 | 11.9% | 97.7% | UNK-Dominant (97.7%) | The Drift Blob |
| 9 | 0 | - | - | Empty on test | Ghost Neighborhood |
| 10 | 270 | 18.5% | 18.2% | APPSEV Cluster | Node-Card Health Broadcast |
| 11 | 0 | - | - | Empty on test | Ghost Neighborhood |
| 12 | 19 | 0.0% | 17.2% | Background Noise | Planned Maintenance |
| 13 | 1,157 | 0.4% | 0.1% | KERNMC Cluster | Self-Healing Memory |
| 14 | 2 | 0.0% | 5.0% | Background Noise | Power Miscellany |

## Scenario D shuffled map (matched k=15, D_test; D's selected k=20 changes
nothing material - tag NMI 0.7521 vs 0.7322)

| cluster | windows | alert-window rate | UNK% | dominant tag (share) | draft name | human name |
|---|---:|---:|---:|---|---|---|
| 0 | 1,000 | 6.6% | 3.7% | KERNRTSP (0.55) | Mixed Traffic | Kernel Response, Mixed |
| 1 | 8,672 | 0.8% | 0.0% | KERNDTLB (0.93) | KERNDTLB Cluster | DTLB Error Background |
| 2 | 1,274 | 0.7% | 0.0% | APPSEV (1.00) | APPSEV Cluster | App-Severity Events |
| 3 | 1,738 | 0.0% | 0.0% | none (-) | Background Noise | Silent Background |
| 4 | 1,193 | 3.6% | 0.2% | KERNMC (0.44) | Mixed Traffic | Machine-Check Haze |
| 5 | 592 | 0.0% | 0.0% | none (-) | Background Noise | Silent Background |
| 6 | 453 | 1.3% | 0.0% | APPUNAV (0.83) | APPUNAV Cluster | Service Unavailable |
| 7 | 855 | 92.3% | 0.0% | KERNDTLB (1.00) | KERNDTLB ALERT Cluster | DTLB Alert Storm |
| 8 | 822 | 1.0% | 0.1% | KERNTERM (0.75) | KERNTERM Cluster | Kernel Terminations |
| 9 | 338 | 0.6% | 0.0% | KERNRTSP (0.50) | Mixed Traffic | Kernel Response, Quiet |
| 10 | 311 | 95.8% | 0.0% | KERNSTOR (1.00) | KERNSTOR ALERT Cluster | Storage Alert Cluster |
| 11 | 1,177 | 17.4% | 0.2% | APPSEV (0.50) | Mixed Traffic | App-Severity Mixed |
| 12 | 1,358 | 16.9% | 0.0% | KERNMNTF (0.57) | Mixed Traffic | Maintenance Notices |
| 13 | 304 | 18.4% | 0.0% | KERNSTOR (0.95) | KERNSTOR Cluster | Storage Warnings |
| 14 | 130 | 19.2% | 0.1% | APPREAD (0.96) | APPREAD Cluster | Read Errors |

## Aggregate contrast (the honest slide number)

| measure | official (chronological) | scenario D (shuffled) |
|---|---:|---:|
| empty clusters | 6 of 15 | 0 of 15 |
| largest cluster, share of windows | 68.6% | 42.9% |
| max cluster UNK share | 97.7% | 3.7% |
| clusters above 60% alert windows | 0 | 2 |

## Reading

official map: 6 of 15 empty, one blob holds 68.6% of windows at 97.7% UNK - grouped by unknownness, not meaning. D map at the same k: zero empty, max UNK under 4%, tag-majority names, two clusters at 92-96% alert windows - grouped by failure type. Same algorithm, same k, only the split changed. Cluster ids across the two maps are unrelated.

The official names are the evidence for the limitation already declared: the
chronological map clusters by *vocabulary unfamiliarity* (one 68.6%-of-windows
blob at 97.7% UNK) and the rest are background genres. The D names show what
the same machinery finds when the future stops drifting: storage, DTLB,
termination, maintenance, read-error neighborhoods - including two clusters
that are 92-96% alert windows.

## Files

- `scripts/e7_annex_e_cluster_naming.py` (this memo's generator)
- `reports/tables/e_annex_official_cluster_names.csv`
- `reports/tables/e_annex_scenarioD_cluster_names.csv`
- `reports/tables/e_annex_e_summary.json`
