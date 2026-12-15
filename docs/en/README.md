# Supercomputer Alert Classification from System Logs (BGL)

Predicting alerts from 4.7 million BlueGene/L (LLNL) log lines. This rebuild
is not about one high score - it is about an **auditable decision chain**:
every parameter has an EDA artifact behind it, success thresholds were written
before the experiments ran, and the test split was evaluated exactly once.
The outcome is three honest negative results, and that is the main product.

Language: [id](../../README.md) | **en**

```mermaid
flowchart TD
  RAW["Raw BGL log<br/>4,747,963 lines · 348,460 alerts"] --> MASK["Masking<br/>IP → ADDRESS · node → NODE · text → template"]
  MASK --> VOC["Template vocabulary<br/>920 templates + 1 UNK = 921 IDs"]
  MASK --> EDA["E1 · EDA, 10 analyses<br/>3 findings that drove decisions:<br/>quiet 96.54% · one node 43.7% of alerts<br/>3,967 new templates after day 30"]

  VOC --> WIN["Fixed windows<br/>30 events · step 30<br/>158,263 windows"]
  WIN --> SPLIT["Chronological 70/15/15 split<br/>train 110,693 · validation 24,083 · test 23,487 windows"]

  SPLIT --> PRED["E4 · next-event top-1 (validation)<br/>GRU 0.8961 · bigram 0.8877<br/>repeat-last 0.8680 · majority 0.0000<br/>GRU +0.84 points vs bar +2.0 → fails"]
  PRED -->|"GRU embeddings"| CLUS["E5 · clustering<br/>GRU k=15 · sil 0.7562<br/>TF-IDF+SVD k=17 · sil 0.6413<br/>k chosen on validation"]
  CLUS -->|"test once, locked"| TEST["Official test (23,487 windows)<br/>binary NMI 0.0337 · tag NMI 0.0731<br/>bars 0.05 / 0.10 → fails<br/>6/15 clusters empty · 97.7% UNK in drift blob"]

  EDA -.->|"S1: no mask"| C["Annex C · masks off<br/>validation UNK 70.55% vs 19.44%<br/>bigram 0.8359 vs 0.8877"]
  EDA -.->|"S2: drop storm node"| B["Annex B · node ablation<br/>val binary NMI 0.0759 → 0.0814<br/>storm is not the validation carrier"]
  EDA -.->|"S3: other window sizes"| A["Annex A · windows 20/30/60<br/>ranking stable · bigram 0.8877"]
  SPLIT -.->|"S4: shuffle windows"| D["Annex D · random split<br/>test UNK 0.21% · tag NMI 0.7521 (k=20)<br/>0/15 empty clusters"]

  TEST --> NAMEO["Annex E · official cluster names<br/>LLM-assisted names, human-audited<br/>post-hoc, not ground truth, no refit"]
  D --> NAMED["Annex E · Scenario D cluster names<br/>LLM-assisted names, human-audited<br/>post-hoc, not ground truth, no refit"]

  NAMEO --> RES["E7 · reports/results.json v3<br/>single source of numbers"]
  NAMED --> RES
  TEST --> RES
```

Dashed boxes = exploratory scenarios; none of them changed the reported
configuration.

## Results at a glance

- Strongest validation model: **bigram, top-1 0.8877** - the cheap baseline wins.
- GRU vs bigram: **+0.84 points** against a pre-registered bar of **+2.0** → fails.
- Clusters vs labels (test): binary NMI **0.0337**, 41-tag NMI **0.0731**
  against bars 0.05 / 0.10 → fails. Test was evaluated **once**, locked in
  `reports/tables/e5_test_lock.json`.
- Pattern mining was skipped before test was touched.
- The negative has a demonstrated cause: **vocabulary drift**. Annex D (random
  split, official train+validation windows only) drops test UNK from 68.45%
  to 0.21% and lifts GRU tag NMI from 0.0731 to 0.7521 at selected k=20
  (0.7322 at matched k=15). The representations were never broken, the future
  was.
- **Two named cluster maps** (post-hoc, exploratory): official map k=15
  (`The Drift Blob`, 6 `Ghost Neighborhood`) and Scenario D map k=15
  (`DTLB Alert Storm` 92.3% alert windows, `Storage Alert Cluster` 95.8%).
  Evidence: `reports/tables/e_annex_official_cluster_names.csv`,
  `reports/tables/e_annex_scenarioD_cluster_names.csv`; details:
  [`docs/en/cluster-names.md`](cluster-names.md).

**Cluster naming note.** The names in Annex E are a post-hoc interpretation
layer: mechanical draft names, then **LLM-assisted names, human-audited**
before commit. They are **not ground-truth labels**, were never used for
training, selection, or evaluation, and involved no refit or re-clustering.
The official map and Scenario D map are kept separate because k-means IDs are
not comparable across runs. Details: [`docs/en/cluster-names.md`](cluster-names.md).

## Start here

| Question | Open |
|---|---|
| Full docs map and authority rules | [`docs/en/MAP.md`](MAP.md) |
| Pipeline from entry point: E0 to E7, commands, artifacts | [`docs/en/pipeline.md`](pipeline.md) |
| Full narrative report (id / en) | [`docs/report.md`](../report.md) / [`docs/en/report.md`](report.md) |
| Evidence for each exploratory scenario (S1-S4, Annex A-E) | [`docs/en/scenarios.md`](scenarios.md) |
| Cluster naming and provenance | [`docs/en/cluster-names.md`](cluster-names.md) |
| Single source of numbers | [`reports/results.json`](../../reports/results.json) |
| Decision log and pre-registration | [`docs/decisions/DECISION-LOG.md`](../decisions/DECISION-LOG.md) |

## Deliverables

- [**`reports/results.json`**](../../reports/results.json): single source of
  numbers (schema v3, including the `exploratory_annex` block).
- **Two named cluster maps** (CSV): `reports/tables/e_annex_official_cluster_names.csv`
  and `reports/tables/e_annex_scenarioD_cluster_names.csv`, explained in
  [`docs/en/cluster-names.md`](cluster-names.md). Post-hoc interpretation, not
  ground truth.
- **Exploratory scenario tables**: `reports/tables/e7_annex_*.csv` and
  `reports/tables/e7_annex_d_*.csv`, carded in
  [`docs/en/scenarios.md`](scenarios.md).
- **Bilingual report**: [`docs/report.md`](../report.md) and
  [`docs/en/report.md`](report.md).
- **Per-stage evidence notes**: [`docs/notes/en/`](../notes/en/).

Status: pipeline E0-E7, annexes, reports, and tests are done. **Not built yet:**
website and unified notebook. Rerun instructions live in
[`docs/en/pipeline.md`](pipeline.md).

## Team and credit

Muhamad Nafi' Mulyo, Bima Satriawan, Ahmad Zaki Fauzan Nabil,
Muhammad Nazwar Fakhrurrozy, Rayyan Binar Ramadhan.
Group 1, Machine Learning.

Dataset: BlueGene/Supercloud logs, Lawrence Livermore National Labs, via
[Loghub](https://github.com/logpai/loghub) (project page:
[USENIX CFDR](https://www.usenix.org/cfdr-data#hpc4)). Citation: Oliner &
Stearley, *What Supercomputers Say* (DSN 2007); Zhu et al., *Loghub*
(ISSRE 2023, [arXiv:2008.06448](https://arxiv.org/abs/2008.06448)).
