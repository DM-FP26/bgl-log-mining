# Supercomputer Alert Classification from System Logs (BGL)

Predicting alerts from 4.7 million BlueGene/L (LLNL) log lines. This rebuild
is not about one high score - it is about an **auditable decision chain**:
every parameter has an EDA artifact behind it, success thresholds were
written before the experiments ran, and the test split was evaluated exactly
once. The outcome is three honest negative results, and that is the main
product.

Language: [id](../README.md) | **en**

```mermaid
flowchart TD
  RAW["Raw log<br/>4,747,963 lines"] --> E0["E0 · verification<br/>published figures match: 0.0000%"]
  E0 --> E1["E1 · EDA, 10 analyses<br/>quiet 96.5% · fat node 43.7%<br/>drift: test UNK 68.45% · circular pre-alerts 99.72%"]
  E1 --> E2["E2 · decision lock<br/>15 rows · frozen 2026-12-09<br/>pre-registered thresholds"]
  E2 --> E3["E3 · fixed windows<br/>158,263 x 30 events · vocab 921 + UNK"]
  E3 --> TR["train<br/>110,693 windows"]
  E3 --> VA["validation<br/>24,083 windows"]
  E3 --> TE["test<br/>23,487 · once · locked"]

  subgraph E4["E4 · next-event top-1 (validation)"]
    direction LR
    M["majority<br/>0.0000"]:::cand
    R["repeat-last<br/>0.8680"]:::cand
    B["bigram<br/>0.8877"]:::win
    G["GRU<br/>0.8961 · +0.84 vs bar +2.0"]:::fail
  end
  TR --> E4
  VA --> E4

  subgraph E5["E5 · clustering (k 2..20, validation silhouette)"]
    direction LR
    T["TF-IDF+SVD(64)<br/>k=17 · sil 0.6413"]:::cand
    GE["GRU embedding<br/>k=15 · sil 0.7562"]:::win
    X["test once<br/>NMI 0.034 / 0.073<br/>bars 0.05 / 0.10"]:::fail
    GE --> X
  end
  TR --> E5
  VA --> E5
  G -.->|embedding| GE
  TE -.-> X

  E4 --> E7["E7 · results.json v3<br/>bilingual report"]:::final
  X --> E7
  E7 -.-> AN["Annex A/B/C + D/E · exploratory, no refit<br/>A: ranking stable · B: storm not the carrier<br/>C: masking helps · D: random split proves drift<br/>E: the two cluster maps get named"]:::cand
  E7 --> FIN["Final: honest negatives<br/>· bigram strongest, GRU fails the +2.0 bar<br/>· clusters miss the labels - drift proven (annex D)<br/>· the protocol is the product: pre-registered, test once"]:::final
  AN -.-> NAM["Interpretation output: two named cluster maps<br/>Drift Blob (97.7% UNK) vs DTLB Alert Storm (92.3%)<br/>e_annex_official_cluster_names.csv · e_annex_scenarioD_cluster_names.csv"]:::final

  classDef fail stroke:#e5484d,stroke-width:2px
  classDef win stroke:#30a46c,stroke-width:2px
  classDef cand stroke:#f5a623,stroke-width:2px
  classDef final stroke:#0ea5e9,stroke-width:2px
```

Green box = selected/strongest, orange = candidate/baseline, red = misses the
pre-registered bar. Dashed arrows = paths that never changed the reported
configuration.

## Results at a glance

- Strongest validation model: **bigram, top-1 0.8877** - the cheap baseline wins
- GRU vs bigram: **+0.84 points** against a pre-registered bar of **+2.0** → fails
- Clusters vs labels (test): binary NMI **0.034**, 41-tag NMI **0.073**
  against bars 0.05 / 0.10 → fails
- Test evaluated **once** (2026-12-13), locked in `e5_test_lock.json`
- The negative is explained, not excused: **vocabulary drift** - tag NMI
  falls from 0.4826 (validation) to 0.0731 (test) because 68.45% of test
  events use templates train never saw. The random-split control (annex D,
  memo 2026-12-14) proves it: on pre-test data UNK drops to 0.21% and tag
  NMI jumps to 0.73 - the representations were never broken, the future was

## Cluster Names (final interpretation output)

Two human-labeled cluster maps (annex E, exploratory, no refit):

**Official map (official embeddings, k=15)** - `reports/tables/e_annex_official_cluster_names.csv`

| Cluster | Windows | Alert Rate | UNK Share | Human Name |
|---:|---:|---:|---:|---|
| 0 | 2,992 | 0.00% | 0.14% | **Kernel Muttering** |
| 1, 2, 4, 5, 9, 11 | 0 | — | — | **Ghost Neighborhood** (empty on test) |
| 3 | 2,047 | 2.88% | 12.47% | **Correctable-Hardware Noise** |
| 6 | 227 | 0.00% | 1.53% | **FPU Alignment Spam** |
| 7 | 666 | 10.06% | 3.83% | **Debugger Death** |
| 8 | 16,107 | 11.92% | **97.69%** | **The Drift Blob** (68.6% of test windows) |
| 10 | 270 | 18.52% | 18.19% | **Node-Card Health Broadcast** |
| 12 | 19 | 0.00% | 17.19% | **Planned Maintenance** |
| 13 | 1,157 | 0.35% | 0.11% | **Self-Healing Memory** |
| 14 | 2 | 0.00% | 5.00% | **Power Miscellany** |

**Scenario-D map (`gru64_d_fixed`, k=15)** - `reports/tables/e_annex_scenarioD_cluster_names.csv`

| Cluster | Windows | Alert Window Rate | Dominant Tag (share) | Human Name |
|---:|---:|---:|---|---|
| 0 | 1,000 | 6.60% | KERNRTSP (0.55) | **Kernel Response, Mixed** |
| 1 | 8,672 | 0.81% | KERNDTLB (0.93) | **DTLB Error Background** |
| 2 | 1,274 | 0.71% | APPSEV (1.00) | **App-Severity Events** |
| 3 | 1,738 | 0.00% | — | **Silent Background** |
| 4 | 1,193 | 3.60% | KERNMC (0.44) | **Machine-Check Haze** |
| 5 | 592 | 0.00% | — | **Silent Background** |
| 6 | 453 | 1.32% | APPUNAV (0.83) | **Service Unavailable** |
| 7 | 855 | **92.28%** | KERNDTLB (1.00) | **DTLB Alert Storm** |
| 8 | 822 | 0.97% | KERNTERM (0.75) | **Kernel Terminations** |
| 9 | 338 | 0.59% | KERNRTSP (0.50) | **Kernel Response, Quiet** |
| 10 | 311 | **95.82%** | KERNSTOR (1.00) | **Storage Alert Cluster** |
| 11 | 1,177 | 17.42% | APPSEV (0.50) | **App-Severity Mixed** |
| 12 | 1,358 | 16.94% | KERNMNTF (0.57) | **Maintenance Notices** |
| 13 | 304 | 18.42% | KERNSTOR (0.95) | **Storage Warnings** |
| 14 | 130 | 19.23% | APPREAD (0.96) | **Read Errors** |

Full tables (with per-cluster rationale) are in the report, annex E:
`docs/en/report.md` · [Bahasa](../report.md). Naming provenance
(LLM-assisted, human-audited): `docs/decisions/MEMO-2026-12-15-cluster-naming.md`.

## What was tested

Every variant uses the same chronological 70/15/15 split, seed 42, and a
vocabulary built from train only. Test was never used to choose anything.

| Stage | Variant | Validation | Test | Verdict |
|---|---|---:|---:|---|
| E4 | majority_next | 0.0000 | - | baseline |
| E4 | repeat_last | 0.8680 | - | strong baseline |
| E4 | bigram | **0.8877** | - | **strongest** |
| E4 | GRU (epoch 7/15) | 0.8961 | - | +0.84 vs bar +2.0 → **fails** |
| E5 | TF-IDF+SVD(64), k=17 | silhouette 0.6413 | not evaluated (not selected) | candidate |
| E5 | GRU embeddings, k=15 | silhouette 0.7562 | NMI 0.034 / 0.073 | selected → **misses bars** |

## Why these negatives are trustworthy

1. **Pre-registered before run.** The thresholds (+2.0 points; NMI 0.05/0.10)
   were written in the decision log and frozen on 2026-12-09, before test
   was touched.
2. **Test once.** The lock is `reports/tables/e5_test_lock.json`; even the
   annex scenarios run on validation only.
3. **Negatives are reported as negatives.** The GRU's +10.3-point gain on
   changed positions is labelled a secondary finding, not smuggled in as
   the headline.
4. **The annex confirms the frozen decisions, it does not steer them.**
   Baseline ranking is stable across windows 20/30/60; masking demonstrably
   helps (exact messages push validation UNK from 19% to 71% and erase
   cluster-label alignment); the storm node is not the carrier of
   clustering on validation. No annex number changed the reported config.

## Running it

```bash
git clone https://github.com/DM-FP26/bgl-log-mining.git
cd bgl-log-mining && git checkout eda-driven
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# place BGL.log in data/raw/ (source: Loghub, see data/raw/README.md)
python scripts/e0_setup.py          # dataset verification
python scripts/e1_eda.py all        # ten EDA analyses
python scripts/e3_preprocess.py     # parser, masks, windows, split
python scripts/e4_baselines.py      # baselines + TF-IDF/SVD
python scripts/e4_train_gru.py --device cuda --epochs 15
python scripts/e5_cluster.py        # clustering + test lock
python scripts/e5_sensitivity.py
python scripts/e7_annex_scenarios.py  # annex A/B/C (exploratory)
python scripts/e7_annex_d_random_split.py  # annex D (memo 2026-12-14)
python scripts/e7_annex_e_cluster_naming.py  # annex E (memo 2026-12-15)
python scripts/e7_results.py        # assemble reports/results.json
python -m pytest tests/ -q
```

Guided tour of the E1 evidence: `notebooks/e1_eda_tour.ipynb`.

## Documentation

- Report: [`docs/report.md`](../report.md) (id) /
  [`docs/en/report.md`](report.md) (en)
- Single source of numbers: [`reports/results.json`](../../reports/results.json)
- Decision log + pre-registration:
  [`docs/decisions/DECISION-LOG.md`](../decisions/DECISION-LOG.md)
- Specification: [`docs/V2-SPEC.md`](../V2-SPEC.md); per-stage notes:
  `docs/notes/` (id) and `docs/notes/en/`

## Limitations

- 68.45% of test events use templates absent from train; without the
  UNK-free view the numbers would look better than reality.
- One node contributes 43.7% of all alerts - alert traffic is not
  independent, and any claim must say so.
- Silhouette is not comparable across feature spaces, and k selection did
  not penalize empty clusters (6 of 15 are empty on test).

## Team and credit

Muhamad Nafi' Mulyo, Bima Satriawan, Ahmad Zaki Fauzan Nabil,
Muhammad Nazwar Fakhrurrozy, Rayyan Binar Ramadhan.
Group 1, Machine Learning.

Dataset: BlueGene/Supercloud logs, Lawrence Livermore National Labs, via
[Loghub](https://github.com/logpai/loghub) (project page:
[USENIX CFDR](https://www.usenix.org/cfdr-data#hpc4)). Citation: Oliner &
Stearley, *What Supercomputers Say* (DSN 2007); Zhu et al., *Loghub*
(ISSRE 2023, [arXiv:2008.06448](https://arxiv.org/abs/2008.06448)).
