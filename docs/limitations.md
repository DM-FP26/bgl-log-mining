# Keterbatasan Proyek

Seluruh angka di bawah bersumber dari `reports/results.json` dan `reports/tables/`.

## 1. Data dan Pembagian
- **Concept drift berat pada data uji.** Sebanyak **60,47%** token pada split `test` adalah `UNK` (dibanding **2,16%** pada `val` dan **0,002%** pada `train`). Setelah OOV backoff (127 dari 157 template baru dipetakan ke template latih terdekat), sisa `UNK` uji **25,15%**. Jendela `test` yang bebas `UNK` sebelum proyeksi hanya **25.356** dari **71.216** jendela (`1.056` ber-alert).
- **Drain3 dipasang pada seluruh aliran pesan** (tanpa label), sehingga daftar *template* terbentuk melihat seluruh rentang waktu, meskipun kosakata model (`241` entri) dan *scaler* klaster hanya dihitung dari `train`.
- **Alert menggerombol (*bursty*) dengan pembagian kronologis.** Sebanyak 99,65% baris alert berada dalam gelombang $\ge 10$ baris, sehingga rasio jendela alert berbeda antarsplit (`9,00%` latih, `6,47%` validasi, `8,43%` uji).
- **Karakteristik dataset era 2005 dan single-dataset.** Tag alert berasal dari sistem Blue Gene/L tahun 2005–2006 dan hanya menggunakan satu dataset, sehingga pola tidak otomatis berlaku pada perangkat keras modern.
- **Aliran jendela mencampur banyak node.** Jendela 20 baris disusun berdasarkan urutan waktu global, bukan dipisah per node.

## 2. Model Deep Learning (LSTM / GRU)
- **Akurasi Top-1 terdongkrak oleh repetisi event.** Baseline sederhana *repeat-last* sudah mencapai **95,76%** dan *bigram* **96,27%** pada semua jendela `test`, mengungguli LSTM (**95,77%**) dan GRU (**96,03%**). Keunggulan model saraf hanya terlihat pada subset bebas `UNK` (**96,03%** vs bigram **95,37%**) serta pada posisi saat event berubah (**45,03%** LSTM / **46,33%** GRU vs **30,10%** bigram).
- **Pergeseran loss diuji sangat dipengaruhi `UNK`.** Mean loss LSTM pada `test` (`0,5950`) berkorelasi positif dengan proporsi `UNK` (`r = 0,2520`; dan pada GRU `r = 0,3828`), sedangkan pada subset bebas `UNK` mean loss turun menjadi `0,1755` (LSTM) dan `0,1823` (GRU).
- **Pelatihan satu seed dan tanpa pencarian hyperparameter besar.** Kedua model hanya dilatih dengan `seed = 42`.

## 3. Klasterisasi (S06 & Penamaan)
- **Kesesuaian dengan label alert masih sedang, belum kuat.** Setelah OOV backoff, NMI tag alert GRU (clustering utama, k=24) **0,1792** dan LSTM (k=48) **0,1564** (BoW `0,0407`, TF-IDF+SVD `0,0364`); ARI alert GRU **0,0786** dan LSTM **0,0488**. *Purity* GRU **95,10%** tetap harus dibaca bersama baseline mayoritas non-alert di `test` yang sudah **91,57%**.
- **Dominasi cluster UNK dan centroid periode latih.** Dari `k = 24` centroid GRU hasil fitting di `train`, hanya **15 cluster** yang aktif di `test`; **9 centroid** berisi pola periode latih (misalnya `#13 Generating core dominan periode latih`, `166.950` jendela latih) dan tidak punya anggota uji. Satu cluster tunggal — `#20 Kebisingan UNK & dump penghitung` — menampung **28.977 jendela (`40,7%` uji)** dengan **99,1%** token `UNK` dan hanya `0,4%` alert.
- **Cakupan alert terkonsentrasi pada satu cluster.** Hanya **1 dari 15 cluster aktif** yang mayoritas ber-alert (`#16 Gagal login ciod & error prefix`, `3.320` jendela, `87,9%` alert), dan cluster ini menangkap **48,58%** (`2.917 / 6.005`) jendela alert di `test`; sisanya tersebar di cluster campuran.

## 4. Penambangan Pola (S03)
- **Cakupan (recall) rendah.** Aturan asosiasi terbaik memang punya confidence `100%` dan lift `2,0`, tetapi hanya muncul di ~`8,4%` jendela pra-alert; sebagian besar alert tidak didahului aturan ini.
- **Lift maksimum 2,0 adalah artefak desain seimbang.** Karena jendela pra-alert (`606`) dan kontrol (`606`) diseimbangkan `50:50`, confidence tidak menggambarkan probabilitas dunia nyata.
- **Penurunan stabilitas temporal.** Pada uji *temporal hold-out* 70/30, median lift 20 aturan teratas turun menjadi **1,77** dan hanya **60%** yang tetap memenuhi ambang lift $\ge 1{,}2$.

## 5. Cakupan Evaluasi yang Masih Terbuka
`eval_anomaly_score.csv` sudah dihitung penuh: AUROC loss di `test` hanya **0,583** (LSTM) dan **0,587** (GRU), dan turun di bawah **0,5** pada subset bebas `UNK`; *loss* belum layak menjadi detektor alert. `eval_val_vs_test.csv` dan `eval_window_size_sensitivity.csv` **belum** dihasilkan oleh `scripts/s07_evaluate.py` meskipun `windows_meta.parquet` dan `parsed.parquet` kini tersedia; keduanya tetap pekerjaan S07 yang belum selesai.

## Saran Pengembangan Berikutnya
1. Perbarui kamus kosakata/template secara berkala (*online/periodic re-indexing*) atau latih embedding dari teks template, bukan hanya ID event, agar template baru tidak bergantung pada proyeksi ke template lama.
2. Evaluasi klasterisasi jendela **per node** (bukan aliran global bercampur antar-node) untuk mengurangi pencampuran pesan tidak terkait.
3. Lengkapi audit `eval_anomaly_score.csv` dan `eval_window_size_sensitivity.csv` setelah `windows_meta.parquet` dan `parsed.parquet` tersedia, lalu uji pada dataset log kedua.
