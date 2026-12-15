# E2 - Kunci keputusan

Status: **dibekukan 2026-12-09** lewat commit; perubahan setelah ini hanya
memo bertanggal di log keputusan.
Berkas keputusan lengkap: `docs/decisions/DECISION-LOG.md` (15 baris).

## Isi kunci

| Kelompok | Keputusan |
|---|---|
| baca berkas | parser struktural; 10 baris rusak dibuang dan dicatat; pesan kosong tetap tipe `<EMPTY>` |
| mask dan template | angka, hex, MAC, IP, node jadi placeholder; template deterministik dari train, tanpa Drain3 |
| jendela | 30 event, langkah = ukuran (tanpa tumpang tindih) |
| split | kronologis 70/15/15 dipotong di celah minimal 1 jam: 3.320.804 / 722.517 / 704.632 event |
| kosakata | template dengan minimal 5 kemunculan di train (920 id) + satu UNK |
| label | biner alert sebagai target utama; 41 tag sebagai analisis kedua; severity hanya baseline |
| model | baseline mayoritas, ulang-terakhir, bigram; lalu GRU kecil |
| clustering | TF-IDF + SVD(64) utama, embedding GRU pembanding; KMeans, k 2..20 lewat silhouette validasi |
| metrik | internal: silhouette, Davies-Bouldin, Calinski-Harabasz; eksternal: NMI, ARI, homogeneity, completeness, purity, untuk dua pandangan label, plus cek label acak dan tampilan tanpa UNK |
| pola | **dilewati** (keputusan tim). Tidak ada pattern mining di rebuild ini |

## Pra-registrasi

- Berguna: NMI biner minimal 0,05; NMI 41 tag minimal 0,10; GRU minimal 2 poin di atas bigram pada validasi.
- Hasil negatif dilaporkan: baseline menang, metrik di bawah ambang.
- E6 dilewati: dicatat di catatan E6 sebagai keputusan E2, bukan hasil.
- Test disentuh sekali, setelah E3 sampai E6 dibekukan. Tidak ada pilihan diubah setelah itu.
- Skenario A/B/C dijalankan setelah pipeline selesai dan dilabeli eksploratif.
- Skenario D (split acak, memo 2026-12-14) dan Lampiran E (penamaan klaster
  post-hoc, memo 2026-12-15) ditambahkan lewat jalur memo bertanggal; lihat
  [`docs/scenarios.md`](../scenarios.md) dan [`docs/cluster-names.md`](../cluster-names.md).

## Risiko yang harus disebut di laporan

- 68,2% event test memakai template yang tidak ada di train; 82% alert test juga. Tanpa tampilan tanpa UNK, angka terlihat lebih baik dari kenyataan.
- Satu node menyumbang 43,7% alert. Klaim pola apa pun di masa depan harus menyebut ini.
- Ambang NMI dan pilihan 30 event adalah penilaian, bukan hasil ukur. Itu ditulis supaya tidak diklaim sebagai bukti.
- Tanpa E6, pertanyaan "pola apa yang mendahului alert" tidak dijawab. Itu batasan yang disebut di laporan, bukan kegagalan.

## Bukti

`reports/tables/e1_*`, `e2_split_candidates.csv`, `e2_vocab_coverage.csv`.
Ringkasan angka: `reports/tables/e1_findings.json`.

## Langkah berikutnya

Selesai: tim menyetujui 15 baris, berkas dibekukan 2026-12-09, dan E3
(preprocessing) mengimplementasikan tabel ini tanpa menambah parameter.
