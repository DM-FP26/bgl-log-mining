# Peta dokumen

Entry point dokumentasi untuk pertanyaan utama project: **dapatkah jendela log
BGL dikelompokkan menjadi kelompok yang bermakna?**
Versi English: [`docs/en/MAP.md`](en/MAP.md).

## Aturan otoritas

| Jenis informasi | Sumber tunggal | Jangan dikutip dari |
|---|---|---|
| Angka dan metrik | `reports/results.json` (+ tabel di `reports/tables/`) | slide, README, salinan manual |
| Keputusan dan pra-registrasi | `docs/decisions/DECISION-LOG.md` + memo bertanggal | catatan tahap, laporan |
| Nama klaster | `docs/cluster-names.md` + tabel `e_annex_*` | label evaluasi / ground truth |
| Alur pipeline dan perintah | `docs/pipeline.md` + `scripts/eN_*.py` | catatan lisan |
| Bukti tiap skenario eksploratif | `docs/scenarios.md` + tabel `e7_annex_*` | ringkasan tanpa path |

## Pilih jalur baca

| Kamu siapa | Urutan baca |
|---|---|
| Presenter (5 menit) | [`README.md`](../README.md) → diagram → aplikasi Streamlit ([`app/main.py`](../app/main.py)) / [`docs/report.md`](report.md) bagian Pertanyaan dan jawaban singkat |
| Penilai / dosen | [`docs/report.md`](report.md) → [`docs/scenarios.md`](scenarios.md) kartu E5, D, E → [`docs/cluster-names.md`](cluster-names.md) |
| Auditor | [`DECISION-LOG.md`](decisions/DECISION-LOG.md) → memo → [`docs/notes/`](notes/) per tahap → `reports/results.json` |
| Yang mau menjalankan ulang | [`docs/pipeline.md`](pipeline.md) → perintah per tahap → `pytest tests/ -q` |
| Yang mencari satu angka | `reports/results.json` (juga diindeks di bawah) |

## Rumah kanonik tiap topik

| Topik | Dokumen |
|---|---|
| Landing project | [`README.md`](../README.md) |
| Jawaban clustering lengkap | [`docs/report.md`](report.md) |
| Dua peta klaster bernama + provenansi | [`docs/cluster-names.md`](cluster-names.md) |
| Kartu bukti E5 resmi + skenario D/E (inti) + A/B/C (pendukung) | [`docs/scenarios.md`](scenarios.md) |
| Pipeline E0-E7 dari titik masuk | [`docs/pipeline.md`](pipeline.md) |
| Dashboard presentasi Streamlit (4 tab, tautan ke sumber GitHub) | [`app/main.py`](../app/main.py) + panduan di [`docs/pipeline.md`](pipeline.md#aplikasi-presentasi-streamlit) |
| Peta dokumen ini | `docs/MAP.md` |
| Catatan bukti per tahap | [`docs/notes/`](notes/) (mirror: [`docs/notes/en/`](notes/en/)) |
| Keputusan beku + memo | [`docs/decisions/`](decisions/) |
| Spesifikasi awal | [`docs/V2-SPEC.md`](V2-SPEC.md) |
| Angka mentah terkonsolidasi | [`reports/results.json`](../reports/results.json) |

## Indeks bukti tahap resmi

| Tahap | Pertanyaan | Script | Artefak utama | JSON key di `results.json` | Catatan |
|---|---|---|---|---|---|
| E0 | Dataset cocok angka publikasi? | `scripts/e0_setup.py` | `reports/tables/e0_dataset_manifest.json` | `dataset`, `environment` | [`notes/e0-setup.md`](notes/e0-setup.md) |
| E1 | Apa yang data katakan untuk memilih parameter clustering? | `scripts/e1_eda.py` | `reports/tables/e1_01..e1_10*.csv`, `e1_findings.json`, `reports/figures/e1_*.png` | `eda` | [`notes/e1-eda.md`](notes/e1-eda.md) |
| E2 | Parameter clustering apa yang dibekukan? | `scripts/e2_decision_support.py` | `reports/tables/e2_split_candidates.csv`, `e2_vocab_coverage.csv` | - | [`notes/e2-decisions.md`](notes/e2-decisions.md) |
| E3 | Parser, mask, jendela, split | `scripts/e3_preprocess.py` | `reports/tables/e3_manifest.json`, `data/processed/*` | `preprocessing` | [`notes/e3-preprocessing.md`](notes/e3-preprocessing.md) |
| E4 | Representasi kandidat (TF-IDF+SVD, embedding GRU) + baseline pendukung | `scripts/e4_baselines.py`, `scripts/e4_train_gru.py` | `e4_baselines.csv`, `e4_representations.json`, `e4_gru_validation.json`, `e4_summary.csv` | `e4` | [`notes/e4-baselines.md`](notes/e4-baselines.md) |
| E5 | **Pertanyaan inti: apakah klaster bermakna?** Test sekali | `scripts/e5_cluster.py`, `scripts/e5_sensitivity.py` | `e5_metrics.json`, `e5_selection.csv`, `e5_validation_sensitivity.csv`, `e5_coverage.csv`, `e5_cluster_profiles.csv`, `e5_test_lock.json` | `e5`, `test_usage` | [`notes/e5-clustering.md`](notes/e5-clustering.md) |
| E6 | Pattern mining? | - (dilewati) | `e1_04`, `e1_09`, `e1_10` | `e6` | [`notes/e6-patterns.md`](notes/e6-patterns.md) |
| E7 | Konsolidasi laporan dan lampiran | `scripts/e7_results.py` | `reports/results.json`, `reports/tables/e7_annex_*` | semua | [`notes/e7-delivery.md`](notes/e7-delivery.md) |

## Indeks bukti skenario (detail di [`scenarios.md`](scenarios.md))

| ID | Peran dalam jawaban | Pertanyaan | Script | Artefak | JSON key |
|---|---|---|---|---|---|
| E5 resmi | **inti** | Apakah klaster selaras label? | `scripts/e5_cluster.py`, `scripts/e5_sensitivity.py` | `e5_*.json/csv`, `e5_test_lock.json` | `e5`, `test_usage` |
| S4 / Lampiran D | **inti** | Apakah drift penyebab klaster tidak bermakna? | `scripts/e7_annex_d_random_split.py` | `e7_annex_d_*.json/csv` | `exploratory_annex.D_random_split` |
| Lampiran E | **inti (interpretasi)** | Apa isi dua peta klaster? | `scripts/e7_annex_e_cluster_naming.py` | `e_annex_official_cluster_names.csv`, `e_annex_scenarioD_cluster_names.csv`, `e_annex_e_summary.json` | `exploratory_annex.E_cluster_naming` |
| S1 / Lampiran C | pendukung | Mask menolong? | `scripts/e7_annex_scenarios.py` | `e7_annex_c_masks.csv`, `e7_annex_summary.json` | `exploratory_annex.C_masks_off` |
| S2 / Lampiran B | pendukung | Badai menopang clustering? | `scripts/e7_annex_scenarios.py` | `e7_annex_b_nodes.csv`, `e7_annex_summary.json` | `exploratory_annex.B_node_stratification` |
| S3 / Lampiran A | pendukung | Ukuran jendela mengubah peringkat? | `scripts/e7_annex_scenarios.py` | `e7_annex_a_windows.csv`, `e7_annex_summary.json` | `exploratory_annex.A_window_size` |

Memo: D → [`MEMO-2026-12-14`](decisions/MEMO-2026-12-14-scenario-d-random-split-diagnostic.md);
E → [`MEMO-2026-12-15`](decisions/MEMO-2026-12-15-cluster-naming.md).

## Status

Selesai: E0-E7, lampiran A-E, laporan dwibahasa, tes (`pytest tests/ -q`),
aplikasi presentasi Streamlit (`app/`). Belum dibangun: notebook terpadu
(hanya ada tur E1 di `notebooks/e1_eda_tour.ipynb`).
