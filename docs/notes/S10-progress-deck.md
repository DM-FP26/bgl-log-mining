# S10. Slide presentasi progres

## Apa yang dilakukan
Kami membangun deck presentasi berbahasa Indonesia `reports/slides/progress-fp.pptx` dengan **15 slide** dalam tema baru. Seluruh slide dihasilkan oleh `scripts/s10_build_slides.py` dari `configs/slides.yaml` (teks tim, jadwal), `reports/results.json` (semua angka), dan tabel di `reports/tables/`. Urutannya: judul, tim, bentuk data (potongan log mentah asli), latar belakang, dua studi pembanding, dataset, EDA, pra-pemrosesan, alur penelitian, model, hasil pola dan next-event, enam keluarga klaster, asal nama klaster, rencana, dan referensi.

## Kenapa dilakukan begitu
- Semua angka dibaca langsung dari `reports/results.json` dan tabel, jadi tidak ada angka yang diketik ulang ke slide.
- Slide "bentuk data" memakai `reports/slides/raw-log-example.png` untuk menunjukkan satu baris log mentah; gambar itu dirujuk langsung oleh script, bukan ditempel manual.
- Hanya dua makalah pembanding agar ringkas, ditambah sumber dataset Oliner dan Stearley (DSN 2007). Daftar lima referensi tetap ada di `docs/references.md`.
- Fokus deck adalah klasterisasi jenis pesan, bukan prediksi alert. Slide klaster menampilkan keluarga, cakupan alert, dan alasan NMI rendah.
- Tema gelap dengan huruf lebih besar dipilih agar angka terbaca dari belakang ruangan.

## Hasil utama
Sumber: `reports/results.json`, `reports/tables/cluster_profiles.csv`, `eval_cluster_families.csv`, `eval_alert_coverage.csv`, `association_rules.csv`.

1. Deck final berisi **15 slide**; judul dan nama tim dari `configs/slides.yaml`.
2. Dataset: **4.747.963 baris**, **396 template**, **474.795 jendela**.
3. Klaster: **15 dari 24** centroid GRU aktif di data uji, dikelompokkan menjadi **6 keluarga**; keluarga UNK (`#20, #12`) menampung **40,7%** jendela uji dengan **99,1%** token `UNK`.
4. Cakupan alert: hanya **1 klaster mayoritas alert** (`#16 Gagal login ciod`, 3.320 jendela, 87,9% alert), yang menangkap **48,58%** dari seluruh jendela alert.
5. Pola: **83 aturan** dan **293 sekuens**; aturan teratas support **0,0421**, confidence **1,0000**, lift **2,0000**.
6. Model: top-1 LSTM **95,77%** (semua jendela), **96,03%** (bebas `UNK`), **45,03%** saat event berubah; Bigram **30,10%** saat berubah.
7. NMI tag alert klaster GRU **0,179**; slide menjelaskan bahwa klaster memisahkan jenis pesan, bukan status alert.

## Yang harus bisa dijelaskan teman satu tim
1. Asal setiap angka di slide: `reports/results.json` dan tabel di `reports/tables/`; script membacanya saat deck dibangun.
2. Alur enam kotak di slide "Pipeline end to end" dan bahwa penambangan pola adalah cabang, bukan masukan klaster.
3. Kenapa slide rencana menandai S08, S09, dan S11 sebagai menyusul.

## Pertanyaan dosen yang mungkin
- Apakah angka di slide bisa dihitung ulang? → Ya, `python scripts/s10_build_slides.py` membangun ulang seluruh 15 slide dari hasil yang tersimpan.
- Kenapa Top-1 tinggi tetapi klaimnya rendah hati? → Repeat-last saja sudah **95,76%**; keunggulan model baru terlihat saat event berubah atau bebas `UNK`.
- Apakah klaster bisa memprediksi alert? → Tidak; hanya 1 klaster mayoritas alert (48,58% jendela alert), sehingga dipakai untuk pemetaan jenis masalah, bukan deteksi.

## Hal yang tidak berjalan sesuai rencana
- `docs/04-lecturer-additions.md` menjadwalkan slide setelah aplikasi S08 selesai. Deck tetap dikerjakan lebih dulu atas keputusan Nafi.
- Slide rencana menandai S07 selesai, padahal `eval_val_vs_test` dan `eval_window_size_sensitivity` belum dihasilkan oleh script S07. `eval_anomaly_score` sudah dihitung penuh. Jangan mengklaim S07 lengkap saat presentasi.
- Versi 13 slide yang lama sempat disunting manual; versi 15 slide sekarang sepenuhnya dihasilkan script, sehingga rebuild tidak lagi menghapus slide apa pun.
