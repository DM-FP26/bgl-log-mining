# S07. Evaluasi dan analisis hasil

## Apa yang dilakukan
Kami menyatukan metrik proyek dari `S01` sampai `S06` ke `reports/tables/final_summary.csv`, memberi nama deskriptif berbahasa Indonesia dan 6 keluarga semantik pada seluruh **24 centroid** clustering utama (GRU, k=24: 15 aktif di data uji, 9 hanya periode latih), mengukur cakupan alert dan pemisahan tag alert per cluster, menyusun lima contoh keberhasilan dan kegagalan, mengukur AUROC loss sebagai skor anomali, dan mendokumentasikan keterbatasan di `docs/limitations.md`.

## Kenapa dilakukan begitu
- Nama cluster mengubah ID angka menjadi label operasional yang langsung terbaca (misalnya `#16 Gagal login ciod & error prefix`), sekaligus membuat grafik ukuran cluster memakai angka yang benar.
- Ada dua pemilihan yang berbeda dan tidak boleh dicampur: model sekuens untuk evaluasi lanjutan tetap dipilih dari **loss validasi** (LSTM `0,3713` < GRU `0,4109`), sedangkan representasi clustering utama dipilih dari **silhouette validasi** setelah OOV backoff (GRU `0,7226` > LSTM `0,7098`, selisih `0,0128` di luar toleransi `0,01`).
- Clustering utama memakai embedding GRU dari jendela yang sudah diproyeksikan OOV (127 dari 157 template baru dipetakan ke template latih terdekat). Metrik next-event tetap memakai jendela UNK asli.
- Pemeriksaan lanjutan (AUROC loss, pemisahan tag) sekarang berjalan karena `windows_meta.parquet` tersedia.

## Hasil utama
Sumber: `reports/results.json`, `reports/tables/final_summary.csv`, `eval_alert_coverage.csv`, `eval_cluster_families.csv`, `eval_tag_separation.csv`, `eval_error_examples.csv`, `eval_anomaly_score.csv`, `eval_dl_loss_distribution.csv`, `cluster_names_all.csv`.

1. **Model sekuens hanya unggul ketika event berubah atau bebas UNK.** Top-1 semua jendela uji: LSTM **95,77%**, GRU **96,03%**, Bigram **96,27%**, Repeat-last **95,76%** (`eval_dl_vs_baselines.png`). Pada subset bebas UNK, LSTM **96,03%** dan GRU **96,02%** mengungguli Bigram **95,37%**; pada posisi perubahan event bebas UNK, LSTM **45,03%** dan GRU **46,33%** jauh melampaui Bigram **30,10%**.
2. **Satu cluster mendominasi alert.** `#16 Gagal login ciod & error prefix` (3.320 jendela) berisi **87,9% alert** dan menampung **2.917 dari 6.005 (48,58%)** jendela alert uji. F1 tag `APPSEV` **0,715** (recall 0,678, precision 0,757); `APPRES` 0,112 dan `APPTO` 0,112.
3. **Cluster terbesar masih noise concept drift.** `#20 Kebisingan UNK & dump penghitung` menampung **28.977 jendela (40,7% uji)**, dengan **99,1%** token UNK dan hanya **0,4%** alert (102 jendela). Nama cluster ini sengaja menyebut kebisingan.
4. **Keluarga rutin dan hardware terpisah rapi secara topik.** *Aktivitas Rutin & Pesan Kosong* (`#5`) memuat **11.809 jendela (16,6%)** dengan **0,34%** alert. *Error Hardware / Memori Terkoreksi* (`#10, #0, #6`) memuat **11.766 jendela (16,5%)** dengan **0,95%** alert. *Kegagalan Aplikasi & I/O* (`#17, #18, #11, #9`) 10.797 jendela (15,2%) dengan **24,6%** alert; *Gangguan Node* 4.531 jendela (6,4%) dengan 3,9% alert; *Kejadian Serius* (`#16`) 3.320 jendela (4,7%) dengan 87,9% alert.
5. **Katalog 24 centroid.** 15 centroid punya anggota uji, 9 hanya muncul di periode latih (misalnya `#13 Generating core dominan periode latih`, 166.950 jendela latih). Daftar lengkap di `cluster_names_all.csv`.
6. **Loss bukan detektor anomali yang baik.** AUROC loss LSTM/GRU di test (semua jendela) hanya **0,583 / 0,587** (AP 0,102 / 0,105 vs baseline 0,0843); pada subset bebas UNK AUROC turun ke **0,464 / 0,446** (< 0,5). Di validasi AUROC juga < 0,5. Median loss alert dan normal di test identik, jadi angka "semua jendela" naik terutama karena jendela UNK, bukan karena sinyal alert.
7. **Pemisahan tag masih tidak merata.** `APPSEV` F1 0,715 tetapi `KERNTERM` hanya 0,129 (recall 0,996, precision 0,069) dan `KERNMC` 0,279. Cluster mengelompokkan jenis pesan, bukan status alert.

Contoh yang dipakai di `eval_error_examples.csv`:
- `berhasil_alert`: `#16` (87,9% alert, 2.917/3.320).
- `berhasil_normal`: `#5` (0,34% alert pada 11.809 jendela).
- `tercampur_unk`: `#20` (99,1% UNK, 102 alert).
- `tercampur_alert`: `#17` (35,1% alert, 2.640/7.514).
- `terlewat_alert`: `#7` (2,56% alert, 86,9% UNK).

## Yang harus bisa dijelaskan teman satu tim
1. Top-1 ~96% tidak otomatis berarti model canggih: *repeat-last* saja **95,76%**; keunggulan LSTM/GRU baru terlihat saat event berubah (45–46% vs 30%).
2. Apa arti 15 cluster aktif dan 6 keluarga: cluster mengelompokkan **topik/jenis pesan**, bukan memprediksi alert. `#16` memang 87,9% alert, tetapi hanya menangkap 48,58% total alert.
3. Batasan wajib: sistem **tidak** memprediksi kegagalan; sisa **25,1%** token UNK di data uji dan AUROC loss ~0,58 menunjukkan sinyal anomali masih lemah.

## Pertanyaan dosen yang mungkin
- Mengapa clustering utama memakai GRU sedangkan evaluasi sekuens memakai LSTM? → Dua kriteria berbeda: clustering memilih silhouette validasi (GRU 0,7226 > LSTM 0,7098), evaluasi sekuens memilih loss validasi (LSTM lebih rendah).
- Mengapa NMI tag naik dari 0,0959? → OOV backoff mengganti token UNK yang nyaris tidak terlatih dengan template terdekat; NMI tag GRU menjadi **0,1792** dan ARI alert **0,0786** (positif).
- Mengapa dari k=24 hanya 15 cluster yang muncul di data uji? → Sembilan centroid berisi pola periode latih (misalnya `generating core` dan `double-hummer alignment`) yang berhenti muncul di validasi dan uji.
- Apakah AUROC 0,58 berarti model bisa mendeteksi alert? → Tidak; pada subset bebas UNK AUROC < 0,5, jadi angka 0,58 terutama berasal dari perbedaan panjang/UNK, bukan sinyal alert.

## Hal yang tidak berjalan sesuai rencana
Versi sebelumnya memakai 48 centroid LSTM; setelah OOV backoff, aturan silhouette memilih GRU k=24, sehingga katalog dan nama cluster diganti. `eval_val_vs_test.csv` dan `eval_window_size_sensitivity.csv` masih belum dihasilkan oleh `s07_evaluate.py` meskipun `windows_meta.parquet` dan `parsed.parquet` kini tersedia; keduanya tetap tercatat sebagai pekerjaan S07 yang belum selesai.
