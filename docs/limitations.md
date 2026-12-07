# Keterbatasan Proyek

Seluruh angka di bawah bersumber dari `reports/results.json` dan `reports/tables/`.

## 1. Data dan Pembagian
- **Concept drift berat pada data uji.** Sebanyak **60,47%** token pada split `test` adalah `UNK` (dibanding **2,16%** pada `val` dan **0,002%** pada `train`). Jendela `test` yang bebas `UNK` hanya **25.356** dari **71.216** jendela (`1.056` ber-alert).
- **Drain3 dipasang pada seluruh aliran pesan** (tanpa label), sehingga daftar *template* terbentuk melihat seluruh rentang waktu, meskipun kosakata model (`241` entri) dan *scaler* klaster hanya dihitung dari `train`.
- **Alert menggerombol (*bursty*) dengan pembagian kronologis.** Sebanyak 99,65% baris alert berada dalam gelombang $\ge 10$ baris, sehingga rasio jendela alert berbeda antarsplit (`9,00%` latih, `6,47%` validasi, `8,43%` uji).
- **Karakteristik dataset era 2005 dan single-dataset.** Tag alert berasal dari sistem Blue Gene/L tahun 2005–2006 dan hanya menggunakan satu dataset, sehingga pola tidak otomatis berlaku pada perangkat keras modern.
- **Aliran jendela mencampur banyak node.** Jendela 20 baris disusun berdasarkan urutan waktu global, bukan dipisah per node.

## 2. Model Deep Learning (LSTM / GRU)
- **Akurasi Top-1 terdongkrak oleh repetisi event.** Baseline sederhana *repeat-last* sudah mencapai **95,76%** dan *bigram* **96,27%** pada semua jendela `test`, mengungguli LSTM (**95,77%**) dan GRU (**96,03%**). Keunggulan model saraf hanya terlihat pada subset bebas `UNK` (**96,03%** vs bigram **95,37%**) serta pada posisi saat event berubah (**45,03%** LSTM / **46,33%** GRU vs **30,10%** bigram).
- **Pergeseran loss diuji sangat dipengaruhi `UNK`.** Mean loss LSTM pada `test` (`0,5950`) berkorelasi positif dengan proporsi `UNK` (`r = 0,2520`; dan pada GRU `r = 0,3828`), sedangkan pada subset bebas `UNK` mean loss turun menjadi `0,1755` (LSTM) dan `0,1823` (GRU).
- **Pelatihan satu seed dan tanpa pencarian hyperparameter besar.** Kedua model hanya dilatih dengan `seed = 42`.

## 3. Klasterisasi (S06 & Penamaan)
- **Kesesuaian dengan label alert masih lemah.** NMI terhadap tag alert untuk LSTM hanya **0,0959** (GRU `0,0787`, BoW `0,0407`, TF-IDF+SVD `0,0364`) dan ARI alert bernilai negatif (**-0,0446**; rata-rata 3 seed `-0,0575`). *Purity* **92,30%** tidak boleh dibaca sendirian karena baseline mayoritas non-alert di `test` sudah **91,57%**.
- **Dominasi cluster UNK dan centroid kosong di `test`.** Dari `k = 48` centroid hasil fitting di `train`, hanya **23 cluster** yang aktif di `test` (20 cluster pola periode latih seperti `#28 Generating core` yang punya `166.829` jendela di `train` hilang di `val`/`test`, dan 5 centroid kosong di semua split). Satu cluster tunggal — `#34 Pesan tak dikenal (UNK) + debugger mati` — menampung **43.870 jendela (`61,60%` uji)** dengan **96,82%** token `UNK`.
- **Cakupan alert terkonsentrasi rendah.** Hanya **1 cluster** yang mayoritas ber-alert (`#38 Kernel dihentikan (kernel terminated)`, `518` jendela, `100%` alert), yang hanya mencakup **8,63%** (`518 / 6.005`) dari seluruh jendela alert di `test`.

## 4. Penambangan Pola (S03)
- **Cakupan (recall) rendah.** Aturan asosiasi terbaik memang punya confidence `100%` dan lift `2,0`, tetapi hanya muncul di ~`8,4%` jendela pra-alert; sebagian besar alert tidak didahului aturan ini.
- **Lift maksimum 2,0 adalah artefak desain seimbang.** Karena jendela pra-alert (`606`) dan kontrol (`606`) diseimbangkan `50:50`, confidence tidak menggambarkan probabilitas dunia nyata.
- **Penurunan stabilitas temporal.** Pada uji *temporal hold-out* 70/30, median lift 20 aturan teratas turun menjadi **1,77** dan hanya **60%** yang tetap memenuhi ambang lift $\ge 1{,}2$.

## 5. Cakupan Evaluasi yang Menunggu Data Lokal Penuh
Pada clone lokal ini, berkas mentah/menengah (`data/interim/parsed.parquet` dan `data/processed/windows_meta.parquet`) tidak di-commit ke git, sehingga pemeriksaan lanjutan S07 yang membutuhkan label per jendela penuh di `val`/`test` atau pembentukan ulang ukuran jendela (`eval_anomaly_score.csv`, `eval_val_vs_test.csv`, `eval_window_size_sensitivity.csv`) hanya akan dijalankan oleh `scripts/s07_evaluate.py` ketika `BGL.log` diproses ulang lewat `s01`–`s02`.

## Saran Pengembangan Berikutnya
1. Perbarui kamus kosakata/template secara berkala (*online/periodic re-indexing*) atau gunakan representasi teks pesan langsung agar event baru tidak runtuh menjadi satu cluster `UNK`.
2. Evaluasi klasterisasi jendela **per node** (bukan aliran global bercampur antar-node) untuk mengurangi pencampuran pesan tidak terkait.
3. Lengkapi audit `eval_anomaly_score.csv` dan `eval_window_size_sensitivity.csv` setelah `windows_meta.parquet` dan `parsed.parquet` tersedia, lalu uji pada dataset log kedua.
