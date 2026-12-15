# Pipeline dari titik masuk

Alur lengkap E0 sampai E7 untuk menjawab pertanyaan utama: **dapatkah jendela
log BGL dikelompokkan menjadi kelompok yang bermakna?** Script, perintah,
masukan, keluaran, dan bukti. Ringkasan angka ada di `reports/results.json`;
peta dokumen di [`MAP.md`](MAP.md). Versi English:
[`docs/en/pipeline.md`](en/pipeline.md).

## Alur data

`data/raw/BGL.log` → parser + mask + template (E3) → `data/processed/windows_X.npy`
dan `windows_meta.parquet` (158.263 x 30) → split kronologis 70/15/15 →
E4 representasi kandidat (TF-IDF+SVD, embedding GRU) + baseline pendukung →
E5 clustering (k 2..20, pilih di validasi) → test sekali →
E7 `reports/results.json` + dua peta klaster bernama (Lampiran E). Diagnostik
drift Lampiran D berjalan sesudah pembekuan dan menjadi bagian inti jawaban;
pengecekan A/B/C pendukung. Tidak ada lampiran yang mengubah konfigurasi.

## Tahap per tahap

| Tahap | Masuk | Script / perintah | Keluaran | Bukti | Status |
|---|---|---|---|---|---|
| E0 | `data/raw/BGL.log`, `configs/base.toml` | `scripts/e0_setup.py --force` | `reports/tables/e0_dataset_manifest.json` | `reports/results.json` → `dataset`, `environment` | gate lulus, selisih 0% |
| E1 | `data/raw/BGL.log` | `scripts/e1_eda.py prep --force` lalu `scripts/e1_eda.py analyse` (atau `all --force`) | `data/interim/e1_*`, `reports/tables/e1_01..e1_10*.csv`, `e1_templates.csv`, `e1_findings.json`, `reports/figures/e1_*.png` | `results.json` → `eda`; [`notes/e1-eda.md`](notes/e1-eda.md) | 10 analisis selesai |
| E2 | tabel E1 | `scripts/e2_decision_support.py` | `reports/tables/e2_split_candidates.csv`, `e2_vocab_coverage.csv`; [`decisions/DECISION-LOG.md`](decisions/DECISION-LOG.md) dibekukan 2026-12-09 | 15 baris terkunci + pra-registrasi | beku, perubahan hanya lewat memo |
| E3 | tabel E2 + log mentah | `scripts/e3_preprocess.py --force` | `data/processed/windows_X.npy`, `windows_meta.parquet`, `vocab.json`; `reports/tables/e3_manifest.json` | `results.json` → `preprocessing`; [`notes/e3-preprocessing.md`](notes/e3-preprocessing.md) | 158.263 jendela, 921 ID kosakata |
| E4 | `windows_X.npy`, `windows_meta.parquet` | `scripts/e4_baselines.py --force`; `scripts/e4_train_gru.py --device cuda --epochs 15` | `e4_baselines.csv`, `e4_representations.json`, `e4_gru_validation.json`, `e4_summary.csv`, `e4_gru_history.csv`; `artifacts/runs/e4_20261210_201742/` | `results.json` → `e4`; [`notes/e4-baselines.md`](notes/e4-baselines.md) | representasi + baseline pendukung |
| E5 | representasi E4 | `scripts/e5_cluster.py`; `scripts/e5_sensitivity.py` | `e5_selection.csv`, `e5_validation_sensitivity.csv`, `e5_metrics.json`, `e5_coverage.csv`, `e5_cluster_profiles.csv`, `e5_test_lock.json` | `results.json` → `e5`, `test_usage`; [`notes/e5-clustering.md`](notes/e5-clustering.md) | **pertanyaan inti**; test 1 kali, gagal ambang NMI |
| E6 | gerbang viabilitas E1 | - (dilewati) | `e1_04`, `e1_09`, `e1_10` sebagai bukti keputusan | `results.json` → `e6`; [`notes/e6-patterns.md`](notes/e6-patterns.md) | dilewati oleh E2 |
| E7 | semua tabel tahap | `scripts/e7_results.py --force` | `reports/results.json` (skema v3) | semua key `results.json`; [`notes/e7-delivery.md`](notes/e7-delivery.md) | sumber tunggal angka |

## Lampiran: inti jawaban dan pendukung

| ID | Peran | Perintah | Bukti | Kartu |
|---|---|---|---|---|
| D / S4 | **inti**: diagnostik drift (split acak) | `scripts/e7_annex_d_random_split.py` | `e7_annex_d_summary.json`, `e7_annex_d_*.csv`, key `exploratory_annex.D_random_split` | [`scenarios.md`](scenarios.md) |
| E / nama | **inti**: interpretasi dua peta klaster | `scripts/e7_annex_e_cluster_naming.py` | `e_annex_official_cluster_names.csv`, `e_annex_scenarioD_cluster_names.csv`, `e_annex_e_summary.json`, key `exploratory_annex.E_cluster_naming` | [`cluster-names.md`](cluster-names.md) |
| A / S3 | pendukung: ukuran jendela 20/30/60 | `scripts/e7_annex_scenarios.py` | `e7_annex_a_windows.csv`, `e7_annex_summary.json`, key `exploratory_annex.A_window_size` | [`scenarios.md`](scenarios.md) |
| B / S2 | pendukung: ablation node badai | `scripts/e7_annex_scenarios.py` | `e7_annex_b_nodes.csv`, `e7_annex_summary.json`, key `exploratory_annex.B_node_stratification` | [`scenarios.md`](scenarios.md) |
| C / S1 | pendukung: masks off | `scripts/e7_annex_scenarios.py` | `e7_annex_c_masks.csv`, `e7_annex_summary.json`, key `exploratory_annex.C_masks_off` | [`scenarios.md`](scenarios.md) |

## Aplikasi presentasi (Streamlit)

Dashboard baca-saja di `app/` untuk presentasi dan tanya-jawab. Tidak
menghitung ulang metrik: semua angka dibaca dari `reports/results.json`,
`reports/tables/`, dan `reports/figures/`; kosakata dibaca dari
`data/processed/vocab.json` dengan fallback ke `vocab_sample.json` lalu 920
template di `e1_templates.csv`.

Dari clone baru: pastikan berada di branch `eda-driven` (`git checkout
eda-driven`) lalu pasang dependensi aplikasi (`pip install streamlit plotly
pandas`).

```bash
source .venv/bin/activate
streamlit run app/main.py
```

| Tab | Isi |
|---|---|
| Overview | Kartu vonis, statistik kunci test resmi, ringkasan E4 |
| Clusters | Perbandingan berdampingan peta klaster resmi vs skenario D (`e_annex_*_cluster_names.csv`) |
| Live Parser | Sandbox baris log: `parse_line` → masking/template → ID kosakata atau UNK |
| Checks | Sub-tab Drift Proof, Robustness, Models, Charts, Rules |

Istilah penting yang digarisbawahi menaut langsung ke file dan rentang baris di
GitHub (`app/code_refs.py`); basis repo/branch diambil dari remote `origin` dan
HEAD, bisa dioverride lewat `GITHUB_REPO_URL` dan `GITHUB_BRANCH`.

## Urutan menjalankan ulang

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# letakkan BGL.log di data/raw/ (sumber: Loghub, lihat data/raw/README.md)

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

Catatan: E4 GRU dijalankan di GPU anggota tim (lihat lingkungan di catatan E4);
jalur `--sample` hanya untuk memeriksa pipa, bukan hasil. Tur bukti E1:
`notebooks/e1_eda_tour.ipynb`.
