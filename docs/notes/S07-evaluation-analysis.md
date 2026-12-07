# S07. Evaluasi dan analisis hasil

## Apa yang dilakukan
Kami menyatukan seluruh metrik proyek dari `S01` sampai `S06` ke `reports/tables/final_summary.csv`, memberi **nama deskriptif berbahasa Indonesia dan 6 keluarga semantik** pada seluruh 48 centroid cluster (23 cluster aktif di data uji dan 25 centroid periode latih/kosong), mengukur cakupan alert dan pemisahan tag alert per cluster bernama, menyusun contoh keberhasilan dan kegagalan klasterisasi, serta mendokumentasikan keterbatasan di `docs/limitations.md`.

## Kenapa dilakukan begitu
- Pemberian nama cluster mengubah ID angka (`0..47`) menjadi label operasional yang langsung terbaca manusia (misalnya `#38 Kernel dihentikan` vs `#34 Pesan tak dikenal (UNK) + debugger mati`), sekaligus memperbaiki skala grafik ukuran cluster agar `43.870` tidak salah dibaca sebagai `43,87`.
- Pemilihan model untuk evaluasi lanjutan tetap memakai data validasi (`loss` validasi LSTM `0,3713` < GRU `0,4109` dan `NMI tag` validasi LSTM `0,1409` > GRU `0,1288`), bukan melihat data uji.
- Bagian evaluasi yang membutuhkan label `windows_meta.parquet` (`AUROC` loss vs alert, `val vs test`) dan `parsed.parquet` (sensitivitas ukuran jendela) dipisahkan agar `s07_evaluate.py` tidak pernah memalsukan angka ketika file besar belum tersedia di clone lokal.

## Hasil utama
Sumber: `reports/results.json`, `reports/tables/final_summary.csv`, `reports/tables/eval_alert_coverage.csv`, `reports/tables/eval_cluster_families.csv`, `reports/tables/eval_tag_separation.csv`, `reports/tables/eval_error_examples.csv`, `reports/tables/eval_dl_loss_distribution.csv`, `reports/tables/cluster_names_all48.csv`.

1. **Model sekuens hanya unggul ketika event berubah atau bebas UNK.** Top-1 semua jendela uji: LSTM **95,77%**, GRU **96,03%**, Bigram **96,27%**, Repeat-last **95,76%** (`eval_dl_vs_baselines.png`). Pada subset bebas `UNK`, LSTM (**96,03%**) dan GRU (**96,02%**) mengungguli Bigram (**95,37%**); pada posisi perubahan event bebas `UNK`, LSTM (**45,03%**) dan GRU (**46,33%**) jauh melampaui Bigram (**30,10%**).
2. **Hanya 1 dari 23 cluster uji yang murni mayoritas alert.** `#38 Kernel dihentikan (kernel terminated)` berisi **518 jendela (100% alert)** dan memisahkan tag `KERNTERM` dengan sangat tajam (pada sampel 29.976 jendela di `umap_sample.npz`: F1 **0,9835**, precision **98,58%**, recall **98,11%**). Namun cluster ini hanya mencakup **8,63%** (`518 / 6.005`) dari seluruh jendela alert di `test`.
3. **Sebagian besar data uji jatuh ke satu cluster *concept drift*.** Keluarga *Kebisingan / Event Baru (UNK)* (`#34 Pesan tak dikenal (UNK) + debugger mati`) menampung **43.870 jendela (`61,60%` uji)** dengan **96,82%** token `UNK` dan **4.862 jendela alert** (`11,08%` alert), sehingga banyak tag seperti `APPSEV` (F1 `0,1511`), `KERNREC` (`0,0226`), `APPRES` (`0,0125`), dan `APPTO` (`0,0112`) tercampur di dalamnya (`eval_tag_separation.csv`).
4. **Keluarga aktivitas rutin & hardware terkoreksi terpisah rapi secara topik.** *Aktivitas Rutin & Pesan Kosong* (`#30, #17, #46, #16`) memuat **10.743 jendela (`15,09%` uji)** dengan **0% alert**, dan *Error Hardware / Memori Terkoreksi* (`#8, #36, #43, #6, #4, #23`) memuat **10.332 jendela (`14,51%`)** dengan hanya `0,86%` alert (`eval_cluster_families.csv`).
5. **Analisis pergeseran 48 centroid (`cluster_names_all48.csv`).** Sebanyak **43 centroid** aktif di `train` (terbesar `#28 Generating core dominan periode latih` dengan `166.829` jendela), tetapi **20 centroid periode latih tidak pernah muncul di `val` maupun `test`**, menyisakan **23 centroid aktif di `test`** dan **5 centroid kosong** di semua split.

## Yang harus bisa dijelaskan teman satu tim
1. Kenapa Top-1 tinggi (~96%) tidak otomatis berarti model canggih: menebak event berulang (*repeat-last*) saja sudah **95,76%**; keunggulan LSTM/GRU baru tampak saat event berubah.
2. Apa arti 23 cluster bernama dan 6 keluarga besar: cluster mengelompokkan **topik/jenis pesan**, bukan memprediksi alert (`#38 Kernel dihentikan` memang 100% alert, tetapi hanya 8,63% dari total alert).
3. Batasan wajib yang harus disampaikan: sistem **tidak** memprediksi kegagalan dan sangat terpengaruh *concept drift* (**60,47%** token `UNK` di data uji).

## Pertanyaan dosen yang mungkin
- Mengapa dari `k=48` hanya 23 cluster yang muncul di data uji? → Karena 20 cluster berisi pola periode latih (seperti `generating core` dan `double-hummer alignment`) yang berhenti muncul di validasi dan uji, ditambah 5 centroid yang selalu kosong.
- Apakah NMI `0,0959` cukup baik untuk deteksi anomali? → Tidak; nilai ini menunjukkan embedding LSTM membawa sinyal topik lebih baik daripada BoW (`0,0407`) dan label acak (`0,0019`), tetapi terlalu lemah untuk dipakai sebagai detektor alert.
- Mengapa Cluster `#34` paling besar sekaligus punya ribuan alert? → Karena seluruh event baru di periode uji jatuh ke token `UNK` dan mengumpul di `#34` (`96,82%` token UNK).

## Hal yang tidak berjalan sesuai rencana
Pada clone lokal ini, `data/processed/windows_meta.parquet` dan `data/interim/parsed.parquet` tidak tersedia (karena file besar tidak di-commit ke git). Akibatnya `eval_tag_separation.csv` dihitung pada 29.976 sampel terstratifikasi `umap_sample.npz`, sedangkan `eval_anomaly_score.csv`, `eval_val_vs_test.csv`, dan `eval_window_size_sensitivity.csv` belum dijalankan sampai `BGL.log` diproses ulang di `data/raw/`.
