# Laporan - Clustering log superkomputer BGL (rebuild EDA-driven)

Sumber tunggal angka: [`reports/results.json`](../reports/results.json).
Peta dokumen: [`MAP.md`](MAP.md). Alur pipeline: [`pipeline.md`](pipeline.md).
Kartu bukti skenario: [`scenarios.md`](scenarios.md). Penamaan klaster:
[`cluster-names.md`](cluster-names.md). Keputusan:
[`decisions/DECISION-LOG.md`](decisions/DECISION-LOG.md). Versi English:
[`docs/en/report.md`](en/report.md).

## Pertanyaan dan jawaban singkat

**Pertanyaan utama: dapatkah jendela log superkomputer BGL dikelompokkan
menjadi kelompok yang bermakna?**

Jawaban singkat: **secara geometri ya, secara semantik tidak pada test
kronologis.** Klaster terbentuk rapi secara internal tetapi tidak selaras
dengan label alert. Penyebabnya drift kosakata: mayoritas event test memakai
template yang tidak pernah dilihat train. Saat drift dihilangkan dengan split
acak yang jujur (Lampiran D, hanya jendela train+validasi resmi), struktur
klaster yang bermakna muncul.

| aspek | hasil |
|---|---|
| geometri klaster (test) | silhouette 0.8685, Davies-Bouldin 1.019, Calinski-Harabasz 9.993 |
| label biner (test) | NMI 0.0337, ARI -0.0732 (ambang NMI 0,05 → **gagal**) |
| 41 tag (test, n=2.100) | NMI 0.0731, ARI 0.0181 (ambang NMI 0,10 → **gagal**) |
| cek label acak | NMI 0.0002 |
| bentuk klaster | 6 dari 15 kosong; cluster dominan 68,6% jendela test, 95,1% alert test, 97,7% UNK |
| test dievaluasi | 1 kali (2026-12-13T21:27:52), kunci `reports/tables/e5_test_lock.json` |
| penyebab | 68,45% event test UNK; Lampiran D: UNK 0,21%, NMI tag 0.7521 (k=20) / 0.7322 (k=15) |

**Bukti:** `results.json` → `e5`, `test_usage`, `exploratory_annex`;
[`notes/e5-clustering.md`](notes/e5-clustering.md); kartu E5 resmi dan
Lampiran D/E di [`scenarios.md`](scenarios.md).

## Data, keputusan, dan jendela (E0-E3)

Log BGL (Loghub): 4.747.963 baris, 348.460 alert (7,34%), 41 tag, rentang 215
hari. Angka cocok dengan publikasi (selisih 0,0000%). EDA menggerakkan
keputusan E2 yang dibekukan 2026-12-09, lalu E3 mengimplementasikannya tanpa
parameter tambahan.

| temuan | angka | akibat di desain |
|---|---|---|
| waktu hening | 96,54% jam berada di celah > 60 s; median antar-baris 0,026 s | jendela berbasis event, bukan waktu |
| dominasi sumber | satu node 43,7% alert; badai terbesar 152.183 alert | klaster berisiko didominasi satu sumber |
| dominasi waktu | Juni 2005 = 224.979 alert | split kronologis, metrik per periode |
| label vs severity | hanya 40,7% baris `FATAL` yang alert; 62 alert berlevel `FAILURE` | label adalah tag baris, bukan severity |
| drift kosakata | 3.967 dari 4.372 template baru setelah hari ke-30 | split kronologis + tampilan tanpa UNK |
| pra-alert sirkular | 99,72% alert punya alert lebih awal dalam 60 s | E6 pattern mining tidak layak |

Hasil E3: 158.263 jendela @ 30 event, split kronologis 70/15/15
(110.693 / 24.083 / 23.487 jendela; 3.320.804 / 722.517 / 704.632 event),
kosakata 921 ID (920 template + 1 UNK), UNK validasi 19,44%, UNK test 68,45%.
Ambang pra-registrasi: NMI biner ≥ 0,05 dan NMI tag ≥ 0,10; test disentuh
sekali.

**Bukti:** `results.json` → `dataset`, `eda`, `preprocessing`;
`reports/tables/e0_dataset_manifest.json`, `e1_01..e1_10*.csv`,
`e1_findings.json`, `e3_manifest.json`; catatan
[`notes/e0-setup.md`](notes/e0-setup.md) sampai
[`notes/e3-preprocessing.md`](notes/e3-preprocessing.md).

## Representasi untuk clustering (E4, pendukung)

E4 menyiapkan dua kandidat representasi untuk clustering: **TF-IDF+SVD(64)**
dan **embedding GRU**. Sebagai pemeriksaan pendukung, E4 juga menguji prediksi
event berikutnya untuk melihat seberapa jauh model urutan mengalahkan baseline
murah.

| model | semua posisi | tanpa UNK | posisi berubah |
|---|---|---|---|
| majority_next | 0.0000 | 0.0000 | 0.0000 |
| repeat_last | 0.8680 | 0.8432 | 0.0000 |
| bigram | 0.8877 | 0.8650 | 0.2644 |
| GRU (epoch 7/15) | 0.8961 | 0.8762 | 0.3678 |
| selisih GRU - bigram | +0.0084 | +0.0112 | +0.1034 |

Untuk kriteria prediksi, ambang +0,02 tidak tercapai (+0,84 poin), jadi GRU
tidak dinobatkan sebagai model prediksi; kenaikan 10,3 poin di posisi berubah
dicatat sebagai temuan sekunder. Kegagalan itu bukan larangan memakai
embedding-nya: E2 mendaftarkan TF-IDF+SVD dan embedding GRU sebagai kandidat
representasi clustering, dan E5 memilih di antara keduanya di validasi.

**Bukti:** `results.json` → `e4`; `reports/tables/e4_baselines.csv`,
`e4_representations.json`, `e4_gru_validation.json`, `e4_summary.csv`;
[`notes/e4-baselines.md`](notes/e4-baselines.md).

## Clustering: pemilihan dan hasil test (E5, inti)

Pemilihan di validasi: scaler dan KMeans di-fit pada sampel train 200.000
jendela (seed 42); k dicoba 2..20 lewat silhouette validasi; representasi juga
dipilih lewat silhouette validasi.

| representasi | k | silhouette validasi | cluster terisi |
|---|---:|---:|---:|
| TF-IDF + SVD(64) | 17 | 0.6413 | 7 |
| **embedding GRU** | **15** | **0.7562** | 9 |

Terpilih: **embedding GRU, k=15**. Uji sensitivitas validasi (test tidak
disentuh) konsisten: NMI tag 0,4826 (GRU) vs 0,2306 (TF-IDF); NMI biner 0,0759
vs 0,0845.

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
NMI tag turun dari 0,4826 (validasi) ke 0,0731 (test).

Tampilan tanpa UNK di test (petunjuk, bukan klaim utama): biner NMI 0.1313,
ARI 0.0568 (6.306 jendela); tag NMI 0.7563, ARI 0.9096 (hanya 239 jendela,
terlalu kecil untuk klaim).

**Bukti:** `results.json` → `e5`; `reports/tables/e5_selection.csv`,
`e5_validation_sensitivity.csv`, `e5_metrics.json`, `e5_coverage.csv`,
`e5_cluster_profiles.csv`, `e5_test_lock.json`;
[`notes/e5-clustering.md`](notes/e5-clustering.md); kartu E5 resmi di
[`scenarios.md`](scenarios.md).

## Kenapa tidak selaras: drift kosakata (Lampiran D)

Lampiran D adalah diagnostik inti untuk pertanyaan clustering. Jendela utuh
dari official train+validation (134.776) diacak 70/15/15 (D_train 94.343 /
D_val 20.216 / D_test 20.217); model, masking, dan prosedur k sama; official
test tidak dibaca ulang; kosakata dibangun ulang dari D_train (1.816 ID).

| ukuran | E5 resmi (test kronologis) | skenario D (D_test acak) |
|---|---:|---:|
| share UNK event | 68,45% | 0,21% |
| NMI tag GRU (k=15 sebanding) | 0.0731 | 0.7322 |
| NMI biner GRU (k=15) | 0.0337 | 0.1427 |
| NMI tag TF-IDF+SVD | tidak dinilai di test | 0.1741 (k=16) |
| klaster kosong | 6 dari 15 | 0 dari 15 |

Pada k terpilih versi D (k=20), GRU mencapai NMI tag 0.7521 dan biner 0.1489.
Artinya representasinya tidak pernah rusak: saat kosakata dibagi, mesin yang
sama menemukan struktur yang jelas (DTLB Alert Storm 92,3% jendela alert,
Storage Alert Cluster 95,8%). Batasan: D adalah split acak pra-test, bukan
estimasi produksi, tidak membatalkan E5, dan keselarasan biner tetap lemah
(0,14) bahkan tanpa drift.

**Bukti:** `results.json` → `exploratory_annex.D_random_split`;
`reports/tables/e7_annex_d_summary.json`, `e7_annex_d_*.csv`; memo
[`decisions/MEMO-2026-12-14`](decisions/MEMO-2026-12-14-scenario-d-random-split-diagnostic.md);
kartu S4 di [`scenarios.md`](scenarios.md).

## Interpretasi: dua peta klaster bernama (Lampiran E)

Dua peta klaster adalah keluaran interpretatif utama project ini: satu untuk
peta resmi (E5 test, k=15) dan satu untuk peta skenario D (D_test, k=15).

| ukuran | resmi (kronologis) | skenario D (acak) |
|---|---:|---:|
| klaster kosong | 6 dari 15 (Ghost Neighborhood) | 0 dari 15 |
| cluster terbesar | 68,6% jendela (The Drift Blob) | 42,9% jendela |
| share UNK tertinggi | 97,7% | 3,7% |
| cluster dengan >60% jendela alert | 0 | 2 (92,3% dan 95,8%) |

Nama-nama ini adalah **lapisan interpretasi post-hoc**, bukan label: draf
mekanis dari hierarki ringkasan, lalu nama **dibantu LLM dan diaudit manusia**
sebelum commit. Tidak ada refit, tidak ada re-clustering, official test tidak
dibaca ulang, dan nama tidak pernah dipakai untuk training/pemilihan/evaluasi.
Peta resmi dan peta D disajikan terpisah karena ID klaster k-means tidak
sebanding antar run. Tabel lengkap dan alasan per klaster:
[`cluster-names.md`](cluster-names.md).

**Bukti:** `results.json` → `exploratory_annex.E_cluster_naming`;
`reports/tables/e_annex_official_cluster_names.csv`,
`e_annex_scenarioD_cluster_names.csv`, `e_annex_e_summary.json`; memo
[`decisions/MEMO-2026-12-15`](decisions/MEMO-2026-12-15-cluster-naming.md).

## Pengecekan eksploratif pendukung (Lampiran A/B/C)

Kartu bukti lengkap dan perintah reproduce: [`scenarios.md`](scenarios.md).

| ID | pengecekan | status | angka kunci | bukti |
|---|---|---|---|---|
| A / S3 | ukuran jendela 20/30/60 | validasi | peringkat baseline stabil; bigram 0.8877 di ketiganya; k SVD 19/17/18 | `e7_annex_a_windows.csv`, key `A_window_size` |
| B / S2 | ablation node badai | validasi | NMI biner GRU 0.0759 → 0.0814 (batas); badai bukan penopang di validasi | `e7_annex_b_nodes.csv`, key `B_node_stratification` |
| C / S1 | masks off | validasi | UNK validasi 19,44% → 70,55%; bigram 0.8877 → 0.8359; masking menolong | `e7_annex_c_masks.csv`, key `C_masks_off` |

Bukti ringkasan: `reports/tables/e7_annex_summary.json`,
`reports/results.json` → `exploratory_annex`.

## E6 - pattern mining

Dilewati sebelum test disentuh karena gerbang viabilitas E1 gagal (pra-alert
sirkular 99,72%; hanya 968 alert pembuka badai). Alasan dan bukti:
[`notes/e6-patterns.md`](notes/e6-patterns.md). Pertanyaan pola preskursor
tetap tidak dijawab dan dicatat sebagai batasan.

**Bukti:** `results.json` → `e6`; `reports/tables/e1_04_burstiness.csv`,
`e1_09_prealert_overlap.csv`, `e1_10_pattern_viability.csv`.

## Batasan

- 68,45% event test memakai template yang tidak ada di train; tanpa tampilan
  UNK-free hasil terlihat lebih baik dari kenyataan.
- Satu node menyumbang 43,7% alert; lalu lintas alert tidak independen.
- Pemilihan k tidak memberi sanksi klaster kosong; 6 dari 15 kosong di test.
- Silhouette tidak sebanding langsung antar-ruang fitur.
- Run GRU memakai lingkungan berbeda dari pin (torch 2.11.0+cu128, py3.11.9).
- Skenario D memakai split acak pra-test, bukan estimasi performa produksi.
- Rantai preskursor tidak dijawab karena E6 dilewati.

## Reproduksi

Urutan perintah lengkap ada di [`pipeline.md`](pipeline.md). Data mentah tidak
di-commit; lihat `data/raw/README.md` untuk sumber dan sitasi Loghub.
