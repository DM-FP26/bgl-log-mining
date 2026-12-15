# Kartu bukti skenario

Kartu bukti untuk pertanyaan utama: **dapatkah jendela log BGL dikelompokkan
menjadi kelompok yang bermakna?** Tiga kartu pertama adalah inti jawaban:
E5 resmi (hasil clustering), S4/Lampiran D (penyebab drift), dan Lampiran E
(interpretasi dua peta klaster). S1/S2/S3 adalah pengecekan pendukung.
Semua skenario eksploratif dijalankan setelah pipeline dibekukan; tidak ada
yang mengubah konfigurasi yang dilaporkan, dan split test resmi tidak dibaca
ulang oleh lampiran D/E. Versi English: [`docs/en/scenarios.md`](en/scenarios.md).
Alur perintah: [`pipeline.md`](pipeline.md).

---

## E5 resmi (terkunci, inti)

| Field | Isi |
|---|---|
| Peran | **Inti**: menjawab apakah klaster bermakna. |
| Pertanyaan | Apakah klaster 30-event selaras dengan label alert? |
| Status | **Resmi, dibekukan.** Test dievaluasi 1 kali (2026-12-13T21:27:52), kunci `reports/tables/e5_test_lock.json`. |
| Reproduce | `python scripts/e5_cluster.py` lalu `python scripts/e5_sensitivity.py` |
| Bukti | `reports/tables/e5_selection.csv`, `e5_validation_sensitivity.csv`, `e5_metrics.json`, `e5_coverage.csv`, `e5_cluster_profiles.csv`, `e5_test_lock.json`; `results.json` → `e5`, `test_usage` |
| Narasi | [`notes/e5-clustering.md`](notes/e5-clustering.md), [`report.md`](report.md) bagian Clustering |
| Angka kunci | Validasi: GRU embedding k=15 sil 0.7562 vs TF-IDF+SVD k=17 sil 0.6413. Test: silhouette 0.8685; NMI biner 0.0337, NMI tag 0.0731 (ambang 0,05 / 0,10 → gagal); 6/15 klaster kosong; cluster dominan 68,6% jendela, 95,1% alert test, 97,7% UNK |
| Jangan diklaim | Klaster tidak selaras label; silhouette tinggi bukan bukti makna; angka UNK-free tag (NMI 0.7563, n=239) hanya petunjuk |

## S4 / Lampiran D - split acak (inti)

| Field | Isi |
|---|---|
| Peran | **Inti**: membuktikan drift kosakata sebagai penyebab klaster tidak selaras label. |
| Pertanyaan | Kalau split chronological diganti acak atas jendela yang sama, apakah drift adalah penyebab negatif? |
| Yang berubah | Hanya split: jendela utuh official train+validation (134.776) diacak 70/15/15 → D_train 94.343 / D_val 20.216 / D_test 20.217; model, masking, prosedur k sama |
| Status | **Eksploratif, memo bertanggal 2026-12-14.** Test resmi tidak dibaca; kosakata dibangun ulang dari D_train (1.816 ID) |
| Reproduce | `python scripts/e7_annex_d_random_split.py` |
| Bukti | `reports/tables/e7_annex_d_summary.json`, `e7_annex_d_splits.csv`, `e7_annex_d_unk.csv`, `e7_annex_d_ksearch.csv`, `e7_annex_d_models.csv`, `e7_annex_d_clusters.csv`; `results.json` → `exploratory_annex.D_random_split`; memo [`decisions/MEMO-2026-12-14`](decisions/MEMO-2026-12-14-scenario-d-random-split-diagnostic.md) |
| Angka kunci | UNK D_test 0,21% vs test resmi 68,45%; GRU terpilih k=20: NMI tag 0.7521, biner 0.1489; k=15 sebanding: 0.7322 / 0.1427 vs resmi 0.0731 / 0.0337; TF-IDF k=16: 0.1741 / 0.1121; 0/15 klaster kosong |
| Kesimpulan | Drift kosakata terbukti sebagai penyebab utama; representasi tidak rusak, masa depan yang rusak. |
| Jangan diklaim | D_test adalah split acak pra-test, bukan estimasi performa produksi; tidak membatalkan E5; keselarasan biner tetap lemah (0,14) tanpa drift |

## Lampiran E - penamaan klaster post-hoc (inti interpretasi)

| Field | Isi |
|---|---|
| Peran | **Inti (interpretasi)**: membaca isi dua peta klaster yang sudah terkomputasi. |
| Pertanyaan | Nama deskriptif untuk peta klaster resmi dan peta skenario D |
| Status | **Eksploratif, lapisan interpretasi.** Tanpa refit, tanpa re-clustering, test resmi tidak dibaca ulang, tanpa metrik baru |
| Reproduce | `python scripts/e7_annex_e_cluster_naming.py` |
| Bukti | `reports/tables/e_annex_official_cluster_names.csv`, `e_annex_scenarioD_cluster_names.csv`, `e_annex_e_summary.json`; `results.json` → `exploratory_annex.E_cluster_naming`; memo [`decisions/MEMO-2026-12-15`](decisions/MEMO-2026-12-15-cluster-naming.md) |
| Provenansi | Draf mekanis dari hierarki ringkasan; nama **dibantu LLM, diaudit manusia** sebelum commit |
| Angka kunci | Resmi: 6/15 kosong (Ghost Neighborhood), cluster terbesar 68,6% jendela, 97,7% UNK. D: 0/15 kosong, terbesar 42,9%, max UNK 3,7%, 2 klaster >60% alert (92,3% dan 95,8%) |
| Detail | [`cluster-names.md`](cluster-names.md) |

**Jangan pernah menyebut nama klaster sebagai ground truth atau label evaluasi.**
Nama adalah deskripsi post-hoc; ID klaster resmi dan D tidak sebanding.

## S1 / Lampiran C - masks off (pendukung)

| Field | Isi |
|---|---|
| Peran | Pendukung: memeriksa apakah masking menolong representasi clustering. |
| Pertanyaan | Apakah masking menolong atau menyembunyikan sinyal? |
| Yang berubah | Pesan persis sebagai pengganti template termasker; aturan kosakata, jendela, dan resep sama |
| Status | **Eksploratif, pra-registrasi skenario C di DECISION-LOG.** Validasi saja. |
| Reproduce | `python scripts/e7_annex_scenarios.py` |
| Bukti | `reports/tables/e7_annex_c_masks.csv`, `e7_annex_summary.json`; `results.json` → `exploratory_annex.C_masks_off` |
| Angka kunci | Kosakata 65.319 vs 921; UNK validasi 70,55% vs 19,44%; bigram top-1 0.8359 vs 0.8877; bigram UNK-free 0.5218 vs 0.8650; SVD k=7 sil 0.7634 vs k=17 sil 0.6413; NMI biner validasi 0.0000 vs 0.0845 |
| Kesimpulan | Masking menolong generalisasi. |
| Jangan diklaim | Silhouette lebih tinggi untuk pesan persis bukan bukti representasi lebih baik (tidak sebanding antar-ruang fitur) |

## S2 / Lampiran B - node ablation (pendukung)

| Field | Isi |
|---|---|
| Peran | Pendukung: memeriksa apakah clustering ditopang satu node badai. |
| Pertanyaan | Apakah clustering ditopang satu node badai? |
| Yang berubah | Node 43,7%-alert `R30-M0-N9-C:J16-U01` dihapus dari atau dibatasi di dalam fit clustering; evaluasi di validasi penuh |
| Status | **Eksploratif, pra-registrasi skenario B di DECISION-LOG.** Validasi saja. |
| Reproduce | `python scripts/e7_annex_scenarios.py` |
| Bukti | `reports/tables/e7_annex_b_nodes.csv`, `e7_annex_summary.json`; `results.json` → `exploratory_annex.B_node_stratification` |
| Angka kunci | GRU k=15 NMI biner validasi: penuh 0.0759, hapus 0.0778, batas 0.0814 (NMI tag 0.4826 → 0.5014 → 0.5617). TF-IDF k=17: penuh 0.0845, hapus 0.0912, batas 0.1065. Node badai mendominasi 0 jendela validasi |
| Kesimpulan | Di validasi, clustering tidak ditopang badai. |
| Jangan diklaim | Test tidak dibaca ulang; dominasi 95,1% alert test di cluster dominan tetap batasan yang dinyatakan, bukan terbukti/dibantah di sini |

## S3 / Lampiran A - ukuran jendela 20/30/60 (pendukung)

| Field | Isi |
|---|---|
| Peran | Pendukung: memeriksa sensitivitas ukuran jendela. |
| Pertanyaan | Apakah ukuran jendela mengubah peringkat baseline? |
| Yang berubah | Ukuran jendela 20 / 30 / 60 event; baseline + TF-IDF/SVD (GRU tidak dilatih ulang) |
| Status | **Eksploratif, pra-registrasi skenario A di DECISION-LOG.** Validasi saja. |
| Reproduce | `python scripts/e7_annex_scenarios.py` |
| Bukti | `reports/tables/e7_annex_a_windows.csv`, `e7_annex_summary.json`; `results.json` → `exploratory_annex.A_window_size` |
| Angka kunci | Jendela val 36.125 / 24.083 / 12.041; bigram top-1 0.8877 di ketiganya; peringkat bigram > repeat-last > majority stabil; SVD k terbaik 19 / 17 / 18, silhouette 0.6938 / 0.6413 / 0.6881 |
| Kesimpulan | 30 bukan pilihan di ujung pisau; baris 30 mereproduksi angka terkunci persis. |
| Jangan diklaim | GRU tidak diuji ulang; bukan bukti ukuran optimal di luar rentang ini |
