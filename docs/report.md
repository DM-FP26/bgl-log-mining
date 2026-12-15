# Laporan - BGL log mining (rebuild EDA-driven)

Sumber tunggal angka: [`reports/results.json`](../reports/results.json).
Peta dokumen: [`MAP.md`](MAP.md). Alur pipeline: [`pipeline.md`](pipeline.md).
Kartu bukti skenario: [`scenarios.md`](scenarios.md). Penamaan klaster:
[`cluster-names.md`](cluster-names.md). Keputusan:
[`decisions/DECISION-LOG.md`](decisions/DECISION-LOG.md). Versi English:
[`docs/en/report.md`](en/report.md).

## Ringkasan

Pipeline selesai: log mentah → event → jendela tetap → representasi → klaster →
evaluasi jujur. EDA menggerakkan parameter; hasilnya bukan angka bagus, tapi
tiga hasil negatif yang terdokumentasi.

| hal | nilai |
|---|---|
| dataset | BGL (Loghub), 4.747.963 baris, 348.460 alert (7,34%), 215 hari |
| cocok angka publikasi | ya, selisih 0,0000% |
| jendela | 158.263 jendela @ 30 event, 8,81% positif |
| model terkuat di validasi | bigram, top-1 0.8877 |
| GRU vs bigram | +0,84 poin (ambang +2,0) → **gagal** |
| klaster vs label (test) | NMI biner 0.0337; NMI tag 0.0731 (ambang 0,05 / 0,10) → **gagal** |
| pattern mining | **dilewati** sebelum test disentuh |
| test dievaluasi | 1 kali (2026-12-13T21:27:52), kunci `reports/tables/e5_test_lock.json` |

**Bukti:** `results.json` → `dataset`, `preprocessing`, `e4`, `e5`, `e6`,
`test_usage`; catatan [`notes/e0-setup.md`](notes/e0-setup.md) sampai
[`notes/e7-delivery.md`](notes/e7-delivery.md).

## Apa yang datanya katakan

| temuan | angka | akibat di desain |
|---|---|---|
| waktu hening | 96,54% jam berada di celah > 60 s; median antar-baris 0,026 s | jendela berbasis event, bukan waktu |
| dominasi sumber | satu node 43,7% alert; badai terbesar 152.183 alert | klaster/pola berisiko didominasi satu sumber |
| dominasi waktu | Juni 2005 = 224.979 alert | split kronologis, metrik per periode |
| label vs severity | semua alert `FATAL`/`FAILURE`, tapi hanya 40,7% baris `FATAL` yang alert | severity jadi baseline, bukan label |
| drift kosakata | 3.967 dari 4.372 template baru setelah hari ke-30; UNK test 68,45% | split kronologis + laporan tampilan tanpa UNK |
| pra-alert sirkular | 99,72% alert punya alert lain dalam 60 s; rata-rata 658 | E6 tidak layak |

**Bukti:** `results.json` → `eda`; `reports/tables/e1_01..e1_10*.csv`,
`e1_findings.json`; [`notes/e1-eda.md`](notes/e1-eda.md).

## E4 - baseline dan model urutan

Validasi, top-1 prediksi event berikutnya:

| model | semua | tanpa UNK | posisi berubah |
|---|---|---|---|
| majority_next | 0.0000 | 0.0000 | 0.0000 |
| repeat_last | 0.8680 | 0.8432 | 0.0000 |
| bigram | 0.8877 | 0.8650 | 0.2644 |
| GRU (epoch 7/15) | 0.8961 | 0.8762 | 0.3678 |
| selisih GRU - bigram | +0.0084 | +0.0112 | +0.1034 |

Ambang pra-registrasi +0,02 pada semua posisi tidak tercapai. Kenaikan 10,3
poin pada posisi berubah nyata, tapi bukan kriteria yang didaftarkan, jadi
dilaporkan sebagai temuan sekunder. Run GRU diverifikasi: `best.pt` dimuat
ulang di lingkungan kami dan menghasilkan angka yang sama persis pada data
validasi kami.

**Bukti:** `results.json` → `e4`; `reports/tables/e4_baselines.csv`,
`e4_gru_validation.json`, `e4_summary.csv`; [`notes/e4-baselines.md`](notes/e4-baselines.md).

## E5 - clustering

Pemilihan di validasi: embedding GRU, k=15 (silhouette 0.7562 vs TF-IDF+SVD
0.6413 pada k=17). Uji sensitivitas validasi mengonfirmasi pilihan yang sama
lewat NMI tag (0,4826 vs 0,2306).

Test, sekali:

| aspek | nilai |
|---|---|
| silhouette / Davies-Bouldin / Calinski-Harabasz | 0.8685 / 1.019 / 9.993 |
| NMI biner / ARI | 0.0337 / -0.0732 |
| NMI tag / ARI (n=2.100) | 0.0731 / 0.0181 |
| label acak (sanity) | NMI 0.0002 |
| cluster dominan | 68,6% jendela test, 95,1% alert test, 97,7% UNK |
| cluster kosong di test | 6 dari 15 |

Kesimpulan: klaster rapi secara geometri tetapi tidak selaras dengan label.
NMI tag turun dari 0,4826 (validasi) ke 0,0731 (test), konsisten dengan drift
yang diukur di E1. Lampiran D membuktikan sebabnya.

**Bukti:** `results.json` → `e5`; `reports/tables/e5_selection.csv`,
`e5_metrics.json`, `e5_coverage.csv`, `e5_cluster_profiles.csv`,
`e5_test_lock.json`; [`notes/e5-clustering.md`](notes/e5-clustering.md);
kartu E5 resmi di [`scenarios.md`](scenarios.md).

## E6 - pattern mining

Dilewati. Gerbang viabilitas E1 gagal (pra-alert sirkular 99,72%; populasi
pembuka badai hanya 968). Alasan dan bukti:
[`notes/e6-patterns.md`](notes/e6-patterns.md).

**Bukti:** `results.json` → `e6`; `reports/tables/e1_04_burstiness.csv`,
`e1_09_prealert_overlap.csv`, `e1_10_pattern_viability.csv`.

## Penamaan klaster (Lampiran E)

Nama klaster di Lampiran E adalah **lapisan interpretasi post-hoc**, bukan
label. Prosedurnya: draf nama mekanis dari hierarki ringkasan, lalu nama
**dibantu LLM dan diaudit manusia** sebelum commit. Tidak ada refit, tidak ada
re-clustering, test resmi tidak dibaca ulang, dan nama tidak pernah dipakai
untuk training/pemilihan/evaluasi. Peta resmi dan peta skenario D disajikan
terpisah karena ID klaster k-means tidak sebanding antar run. Detail lengkap:
[`cluster-names.md`](cluster-names.md).

**Bukti:** `results.json` → `exploratory_annex.E_cluster_naming`;
`reports/tables/e_annex_official_cluster_names.csv`,
`e_annex_scenarioD_cluster_names.csv`, `e_annex_e_summary.json`;
[`decisions/MEMO-2026-12-15`](decisions/MEMO-2026-12-15-cluster-naming.md).

## Lampiran - cek skenario E2 (eksploratif)

Semua lampiran dijalankan setelah pembekuan pipeline; test resmi tidak dibaca
ulang oleh lampiran D/E dan tidak ada angka yang mengubah konfigurasi
terlapor. Kartu bukti lengkap dan perintah reproduce:
[`scenarios.md`](scenarios.md).

| ID | skenario | status | angka kunci | bukti |
|---|---|---|---|---|
| A / S3 | jendela 20/30/60 | validasi | peringkat stabil; bigram 0.8877 di ketiganya; k SVD 19/17/18 | `e7_annex_a_windows.csv`, key `A_window_size` |
| B / S2 | ablation node badai | validasi | NMI biner GRU 0.0759 → 0.0814 (batas); badai bukan penopang di validasi | `e7_annex_b_nodes.csv`, key `B_node_stratification` |
| C / S1 | masks off | validasi | UNK validasi 19,44% → 70,55%; bigram 0.8877 → 0.8359; masking menolong | `e7_annex_c_masks.csv`, key `C_masks_off` |
| D / S4 | split acak | D_test acak | UNK 68,45% → 0,21%; NMI tag GRU 0.0731 → 0.7521 (k=20), 0.7322 (k=15); drift terbukti | `e7_annex_d_*.csv`, `e7_annex_d_summary.json`, key `D_random_split` |
| E | nama klaster | interpretasi | resmi 6/15 kosong, D 0/15; lihat [`cluster-names.md`](cluster-names.md) | `e_annex_*.csv`, key `E_cluster_naming` |

Bukti ringkasan: `reports/tables/e7_annex_summary.json`,
`e7_annex_d_summary.json`, `reports/results.json` → `exploratory_annex`.
Memo D: [`decisions/MEMO-2026-12-14`](decisions/MEMO-2026-12-14-scenario-d-random-split-diagnostic.md).
Memo E: [`decisions/MEMO-2026-12-15`](decisions/MEMO-2026-12-15-cluster-naming.md).

## Batasan

- 68,45% event test memakai template yang tidak ada di train; tanpa tampilan
  tanpa UNK, angka terlihat lebih baik dari kenyataan.
- Satu node menyumbang 43,7% alert; lalu lintas alert tidak independen.
- Pemilihan k tidak memberi sanksi cluster kosong; 6 dari 15 kosong di test.
- Silhouette tidak sebanding langsung antar-ruang fitur.
- Run GRU memakai lingkungan berbeda dari pin (torch 2.11.0+cu128, py3.11.9).
- Rantai preskursor tidak dijawab karena E6 dilewati.
- Skenario D memakai split acak pra-test, bukan estimasi performa produksi.

## Reproduksi

Urutan perintah lengkap ada di [`pipeline.md`](pipeline.md). Data mentah tidak
di-commit; lihat `data/raw/README.md` untuk sumber dan sitasi Loghub.
