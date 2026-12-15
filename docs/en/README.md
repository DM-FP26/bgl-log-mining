# Clustering BGL Supercomputer Logs

**The main question of this project: can BGL supercomputer log windows be
grouped into meaningful clusters?** This rebuild answers it with an auditable
decision chain: every parameter has an EDA artifact behind it, k/metric
thresholds were written before experiments, and the test split was evaluated
exactly once.

Language: [id](../../README.md) | **en**

```mermaid
flowchart TD
  Q["Main question<br/>Can BGL log windows be clustered<br/>into meaningful groups?"] --> RAW["Raw BGL log<br/>4,747,963 lines · 348,460 alerts"]
  RAW --> MASK["Masking<br/>IP → ADDRESS · node → NODE · text → template"]
  MASK --> VOC["Template vocabulary<br/>920 templates + 1 UNK = 921 IDs"]
  MASK --> EDA["E1 · EDA, 10 analyses<br/>quiet 96.54% · one node 43.7% of alerts<br/>3,967 new templates after day 30"]

  VOC --> WIN["Fixed windows<br/>30 events · step 30 · 158,263 windows"]
  WIN --> SPLIT["Chronological 70/15/15 split<br/>train 110,693 · validation 24,083 · test 23,487 windows"]

  SPLIT --> REP["E4 · representations for clustering<br/>TF-IDF+SVD(64) vs GRU embeddings<br/>supporting next-event: bigram 0.8877 strongest · GRU 0.8961<br/>(+0.84 points vs bar +2.0 → misses that prediction criterion)"]
  REP --> CLUS["E5 · clustering (core)<br/>choose k 2..20 and representation on validation<br/>GRU k=15 · sil 0.7562 &gt; TF-IDF+SVD k=17 · sil 0.6413"]
  CLUS -->|"test once, locked"| TEST["Official test: are the clusters meaningful?<br/>internal: sil 0.8685 · DB 1.019 · CH 9,993<br/>external: binary NMI 0.0337 · tag NMI 0.0731<br/>bars 0.05 / 0.10 → not label-aligned<br/>6/15 clusters empty · drift blob 68.6% windows, 97.7% UNK"]

  SPLIT -.->|"S4: shuffle train+validation windows"| D["Annex D · drift diagnostic<br/>D_test UNK 0.21% vs 68.45%<br/>tag NMI 0.0731 → 0.7521 (k=20) / 0.7322 (k=15)<br/>0/15 empty clusters → structure recovers when vocabulary is shared"]
  TEST --> ANS["Answer<br/>Geometrically, clusters form;<br/>semantically they fail on chronological test due to drift.<br/>Remove drift (Annex D) and the structure recovers."]
  D --> ANS

  EDA -.->|"S1: no mask"| C["Annex C · masks off<br/>validation UNK 70.55% vs 19.44% · bigram 0.8359 vs 0.8877"]
  EDA -.->|"S2: drop storm node"| B["Annex B · node ablation<br/>val binary NMI 0.0759 → 0.0814<br/>storm is not the validation carrier"]
  EDA -.->|"S3: other window sizes"| A["Annex A · windows 20/30/60<br/>ranking stable · bigram 0.8877"]

  ANS --> MAPS["Annex E · two named cluster maps<br/>post-hoc: LLM-assisted names, human-audited<br/>not ground truth, no refit, IDs not comparable"]
  TEST --> MAPS
  D --> MAPS
  MAPS --> OUT["Main deliverables<br/>results.json v3 + two cluster-map tables<br/>e_annex_official_cluster_names.csv<br/>e_annex_scenarioD_cluster_names.csv"]
```

Dashed boxes = exploratory checks; none of them changed the reported
configuration.

## Short answer

- **Geometrically, clusters form.** Official test: silhouette 0.8685,
  Davies-Bouldin 1.019, Calinski-Harabasz 9,993.
- **Semantically, they do not align with labels.** Test: binary NMI **0.0337**,
  41-tag NMI **0.0731** against pre-registered bars 0.05 / 0.10. Shuffled-label
  check: NMI 0.0002. Test was evaluated **once** (2026-12-13), locked in
  `reports/tables/e5_test_lock.json`.
- **Cluster shape is broken.** 6 of 15 clusters are empty on test; one dominant
  cluster holds 68.6% of test windows, 95.1% of test alerts, and 97.7% UNK.
- **The cause is vocabulary drift, not an implementation bug.** 68.45% of test
  events use templates absent from train. Annex D (random split of official
  train+validation windows, official test not re-read) drops D_test UNK to
  0.21% and lifts GRU tag NMI from 0.0731 to 0.7521 at k=20 (0.7322 at matched
  k=15), with 0/15 empty clusters. When vocabulary is shared, meaningful
  structure appears.
- **Two named cluster maps** (post-hoc, exploratory): official map k=15
  (`The Drift Blob`, 6 `Ghost Neighborhood`) and Scenario D map k=15
  (`DTLB Alert Storm` 92.3% alert windows, `Storage Alert Cluster` 95.8%).
- **E4 is supporting representation/comparison, not the goal.** On next-event
  prediction, bigram 0.8877 is strongest; GRU 0.8961 is +0.84 points against a
  +2.0 bar and misses that criterion. The GRU embeddings are still used as a
  clustering representation candidate and were selected on validation (k=15,
  sil 0.7562 vs TF-IDF+SVD k=17, sil 0.6413).

**Cluster naming note.** The names in Annex E are a post-hoc interpretation
layer: mechanical draft names, then **LLM-assisted names, human-audited**
before commit. They are **not ground-truth labels**, were never used for
training, selection, or evaluation, and involved no refit or re-clustering.
The official map and Scenario D map are kept separate because k-means IDs are
not comparable across runs. Details:
[`docs/en/cluster-names.md`](cluster-names.md).

## Start here

| Question | Open |
|---|---|
| Full docs map and authority rules | [`docs/en/MAP.md`](MAP.md) |
| Full narrative report (id / en) | [`docs/report.md`](../report.md) / [`docs/en/report.md`](report.md) |
| Pipeline from entry point: E0-E7, commands, artifacts | [`docs/en/pipeline.md`](pipeline.md) |
| The two cluster maps and naming provenance | [`docs/en/cluster-names.md`](cluster-names.md) |
| Evidence for each exploratory scenario (S1-S4, Annex A-E) | [`docs/en/scenarios.md`](scenarios.md) |
| Streamlit presentation dashboard (4 tabs) | [`app/main.py`](../../app/main.py) + guide in [`docs/en/pipeline.md`](pipeline.md#presentation-app-streamlit) |
| Single source of numbers | [`reports/results.json`](../../reports/results.json) |
| Decision log and pre-registration | [`docs/decisions/DECISION-LOG.md`](../decisions/DECISION-LOG.md) |

## Run the app locally

If you just cloned or pulled this repo and want to open the Streamlit dashboard:

```bash
# 1. clone the repo and enter it
git clone https://github.com/DM-FP26/bgl-log-mining.git
cd bgl-log-mining

# 2. the app lives on the eda-driven branch (not main)
git checkout eda-driven
# already have an old clone? git fetch origin && git checkout eda-driven && git pull

# 3. create a venv and install the app dependencies
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install streamlit plotly pandas

# 4. run from the repo root
streamlit run app/main.py
```

The browser opens at `http://localhost:8501`. Numbers and tables ship with the
repo (`reports/results.json`, `reports/tables/`, `reports/figures/`), so you do
not need to rerun pipeline E0-E7 or download the BGL dataset. `pip install -r
requirements.txt` also works, but pulls in torch for the pipeline and is not
needed just to open the app.

## Deliverables

- [**`reports/results.json`**](../../reports/results.json): single source of
  numbers (schema v3, including the `exploratory_annex` block).
- **Two named cluster maps** (CSV):
  `reports/tables/e_annex_official_cluster_names.csv` and
  `reports/tables/e_annex_scenarioD_cluster_names.csv`, explained in
  [`docs/en/cluster-names.md`](cluster-names.md). Post-hoc interpretation, not
  ground truth.
- **Exploratory scenario tables**: `reports/tables/e7_annex_*.csv` and
  `reports/tables/e7_annex_d_*.csv`, carded in
  [`docs/en/scenarios.md`](scenarios.md).
- **Bilingual report**: [`docs/report.md`](../report.md) and
  [`docs/en/report.md`](report.md).
- **Per-stage evidence notes**: [`docs/notes/en/`](../notes/en/).
- **Streamlit presentation app**: [`app/`](../../app/) reads
  `reports/results.json` plus tables and figures; four tabs (Overview,
  Clusters, Live Parser, Checks), with key terms linked to source lines on
  GitHub. How to run it is in
  [`docs/en/pipeline.md`](pipeline.md#presentation-app-streamlit).

## Limitations

- 68.45% of test events use templates absent from train; the report shows the
  UNK-free view as a hint (binary NMI 0.1313 on 6,306 windows; tag NMI 0.7563
  on 239 windows, too small for the main claim).
- One node contributes 43.7% of alerts; alert traffic is not independent.
- k selection did not penalize empty clusters; 6 of 15 are empty on test.
- Silhouette is not directly comparable across feature spaces.
- Scenario D is a random pre-test split, not a deployment estimate.
- Pattern mining was skipped before test was touched (E1 viability gate);
  precursor-chain questions stay unanswered.

Status: pipeline E0-E7, annexes, reports, tests, and the Streamlit
presentation app ([`app/`](../../app/)) are done. **Not built yet:** unified
notebook (only the E1 tour exists at
[`notebooks/e1_eda_tour.ipynb`](../../notebooks/e1_eda_tour.ipynb)). Rerun and
app instructions live in [`docs/en/pipeline.md`](pipeline.md).

## Team and credit

Muhamad Nafi' Mulyo, Bima Satriawan, Ahmad Zaki Fauzan Nabil,
Muhammad Nazwar Fakhrurrozy, Rayyan Binar Ramadhan.
Group 1, Machine Learning.

Dataset: BlueGene/Supercloud logs, Lawrence Livermore National Labs, via
[Loghub](https://github.com/logpai/loghub) (project page:
[USENIX CFDR](https://www.usenix.org/cfdr-data#hpc4)). Citation: Oliner &
Stearley, *What Supercomputers Say* (DSN 2007); Zhu et al., *Loghub*
(ISSRE 2023, [arXiv:2008.06448](https://arxiv.org/abs/2008.06448)).
