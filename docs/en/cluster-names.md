# Cluster naming (post-hoc)

Canonical home for the two named cluster maps, the main interpretable output
of this project's question: **can BGL logs be grouped into meaningful
clusters?** The names are how we read the clustering result, not evaluation
labels. Indonesian version: [`docs/cluster-names.md`](../cluster-names.md).

## What this is and is not

- **This is a post-hoc interpretation layer.** Names were assigned after the
  E5 clusters and Scenario D clusters were already computed. No refit, no
  re-clustering, no re-reading of the official test split, no new metric.
- **These are not ground-truth labels and not human annotations of windows.**
  There is no "human-labeled cluster" dataset in this project. Humans only
  **audited the LLM-assisted names** before commit.
- **Names are never used** for training, representation selection, k
  selection, thresholds, or evaluation. E5 metrics are computed against the
  original alert/tag labels, not these names.
- **Two separate maps.** The official map (E5, chronological test) and the
  Scenario D map (random split, D_test) must never be row-paired. K-means
  cluster IDs are arbitrary per run: official cluster N and D cluster N are
  unrelated.
- **Empty clusters stay named `Ghost Neighborhood`** as a marker, not as a
  data group. In the official map, 6 of 15 clusters are empty on test.

## Provenance

- Generator: `scripts/e7_annex_e_cluster_naming.py`.
- Memo: [`decisions/MEMO-2026-12-15-cluster-naming.md`](../decisions/MEMO-2026-12-15-cluster-naming.md).
- Data sources: only committed artifacts (`e5_cluster_profiles.csv` and
  Scenario D outputs). Official test was not re-read.
- Procedure: mechanical draft names from the summary hierarchy; final names
  **LLM-assisted, human-audited** before commit. Provenance is also recorded
  in `results.json` → `exploratory_annex.E_cluster_naming.provenance`.
- Recorded deviation: official profiles do not persist a dominant-tag share,
  so the ">60% tag" rule runs only on the Scenario D table.
- Reproduce: `python scripts/e7_annex_e_cluster_naming.py`.
- Evidence: `reports/tables/e_annex_official_cluster_names.csv`,
  `e_annex_scenarioD_cluster_names.csv`, `e_annex_e_summary.json`;
  `results.json` → `exploratory_annex.E_cluster_naming`.

## Official map (E5 test, k=15)

| cluster | windows | alert rate | UNK% | name | rationale |
|---|---:|---:|---:|---|---|
| 0 | 2,992 | 0.0% | 0.1% | Kernel Muttering | top templates `iar`/`dear` register dumps and `<EMPTY>`; 0% alert |
| 1 | 0 | - | - | Ghost Neighborhood | empty on test |
| 2 | 0 | - | - | Ghost Neighborhood | empty on test |
| 3 | 2,047 | 2.9% | 12.5% | Correctable-Hardware Noise | `CE sym` + DDR "detected and corrected"; 2.9% alert |
| 4 | 0 | - | - | Ghost Neighborhood | empty on test |
| 5 | 0 | - | - | Ghost Neighborhood | empty on test |
| 6 | 227 | 0.0% | 1.5% | FPU Alignment Spam | floating point alignment exceptions dominate; 0% alert |
| 7 | 666 | 10.1% | 3.8% | Debugger Death | `ciod pollControlDescriptors` "debugger died" + `<EMPTY>`; 10.1% alert |
| 8 | 16,107 | 11.9% | 97.7% | The Drift Blob | 97.7% UNK events; `rts` "kernel terminated" + future-vocabulary soup; 68.6% of test windows |
| 9 | 0 | - | - | Ghost Neighborhood | empty on test |
| 10 | 270 | 18.5% | 18.2% | Node-Card Health Broadcast | "Node card status: no ALERTs are active"; 18.5% alert |
| 11 | 0 | - | - | Ghost Neighborhood | empty on test |
| 12 | 19 | 0.0% | 17.2% | Planned Maintenance | `PrepareForService` LinkCard shutdown; 0% alert; 19 windows |
| 13 | 1,157 | 0.4% | 0.1% | Self-Healing Memory | instruction cache parity + DDR "detected and corrected"; 0.35% alert |
| 14 | 2 | 0.0% | 5.0% | Power Miscellany | power module not accessible + `Ido` packet timeout; 2 windows |

## Scenario D map (D_test, matched k=15)

| cluster | windows | alert rate | UNK% | dominant tag (share) | name | rationale |
|---|---:|---:|---:|---|---|---|
| 0 | 1,000 | 6.6% | 3.7% | KERNRTSP (0.55) | Kernel Response, Mixed | KERNRTSP share 0.55, no majority; 6.6% alert |
| 1 | 8,672 | 0.8% | 0.0% | KERNDTLB (0.93) | DTLB Error Background | KERNDTLB share 0.93; 0.01% UNK; only 0.8% alert, the silent storm |
| 2 | 1,274 | 0.7% | 0.0% | APPSEV (1.00) | App-Severity Events | APPSEV share 1.00; 0.7% alert |
| 3 | 1,738 | 0.0% | 0.0% | none (-) | Silent Background | no alert tags; 0% alert; 1,738 windows |
| 4 | 1,193 | 3.6% | 0.2% | KERNMC (0.44) | Machine-Check Haze | KERNMC share 0.44, weak majority; 3.6% alert |
| 5 | 592 | 0.0% | 0.0% | none (-) | Silent Background | no alert tags; 0% alert |
| 6 | 453 | 1.3% | 0.0% | APPUNAV (0.83) | Service Unavailable | APPUNAV share 0.83; 1.3% alert |
| 7 | 855 | 92.3% | 0.0% | KERNDTLB (1.00) | DTLB Alert Storm | KERNDTLB share 1.00; 92.3% alert windows |
| 8 | 822 | 1.0% | 0.1% | KERNTERM (0.75) | Kernel Terminations | KERNTERM share 0.75; 1.0% alert |
| 9 | 338 | 0.6% | 0.0% | KERNRTSP (0.50) | Kernel Response, Quiet | KERNRTSP share 0.50; 0.6% alert |
| 10 | 311 | 95.8% | 0.0% | KERNSTOR (1.00) | Storage Alert Cluster | KERNSTOR share 1.00; 95.8% alert windows |
| 11 | 1,177 | 17.4% | 0.2% | APPSEV (0.50) | App-Severity Mixed | APPSEV share 0.50, no majority; 17.4% alert |
| 12 | 1,358 | 16.9% | 0.0% | KERNMNTF (0.57) | Maintenance Notices | KERNMNTF share 0.57; 16.9% alert |
| 13 | 304 | 18.4% | 0.0% | KERNSTOR (0.95) | Storage Warnings | KERNSTOR share 0.95; 18.4% alert |
| 14 | 130 | 19.2% | 0.1% | APPREAD (0.96) | Read Errors | APPREAD share 0.96; 19.2% alert |

## Aggregate contrast

| measure | official (chronological) | Scenario D (shuffled) |
|---|---:|---:|
| empty clusters | 6 of 15 | 0 of 15 |
| largest cluster share | 68.6% of windows | 42.9% of windows |
| max cluster UNK share | 97.7% | 3.7% |
| clusters above 60% alert windows | 0 | 2 (92.3% and 95.8%) |

## Reading

The official map tells the limitation directly: one **The Drift Blob** holds
68.6% of test windows at 97.7% UNK, six **Ghost Neighborhoods**, the rest
background genres. When the future drifts, clustering groups *unfamiliarity*,
not meaning. The D map at the same k shows what the same machine finds when
the future stops drifting: clear failure types, two clusters 92-96% alert.

## Do not claim

- Do not call these names ground-truth labels or "human labels".
- Do not use names to compute accuracy/NMI or select models.
- Do not pair official cluster IDs with D cluster IDs.
- Do not read the D map as production performance (it is a random pre-test split).
