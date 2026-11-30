# Klasterisasi dan Penambangan Pola pada Log Sistem Superkomputer Blue Gene/L Menggunakan Embedding LSTM/GRU

Mata kuliah: Data Mining · Final Project (FP)
Kelompok: [ISI: nomor kelompok] · Anggota: [ISI: lima nama dan NRP]
Dosen pengampu: [ISI: nama dosen] · Departemen Informatika · Tahun 2026

## Abstrak

Log sistem superkomputer berukuran besar dan berupa teks tak terstruktur sehingga sulit diperiksa secara manual. Penelitian ini mengolah 4.747.963 baris log mentah Blue Gene/L (BGL) menjadi 396 jenis kejadian dengan Drain3, lalu membentuk 474.795 jendela berisi 20 kejadian. Model LSTM dan GRU dilatih menebak kejadian berikutnya, dan keadaan tersembunyinya dipakai sebagai embedding yang diklasterkan dengan K-Means serta HDBSCAN. Pola sebelum alert ditambang dengan FP-Growth dan PrefixSpan. Pada data uji, embedding LSTM memberi NMI terhadap tag alert tertinggi di antara K-Means, yaitu 0,096, dibanding 0,041 untuk bag-of-events, tetapi kesesuaian tersebut tetap lemah. Silhouette tertinggi diperoleh TF-IDF+SVD (0,891). Akurasi top-1 LSTM (95,8%) tidak melampaui baseline bigram (96,3%) pada seluruh data uji. Ditemukan 83 aturan asosiasi, dengan aturan teratas ber-lift 2,0 namun hanya mencakup 8,4% jendela pra-alert. Pergeseran perilaku sistem antara periode latih dan uji menyebabkan 60,5% token data uji tidak dikenal oleh model. Aplikasi Streamlit yang dibangun membantu eksplorasi log, tetapi hasil penelitian ini tidak dapat diklaim mampu memprediksi kegagalan sistem.

**Kata kunci:** log sistem, klasterisasi, penambangan pola, LSTM, GRU, Blue Gene/L.

---

## Bab I Pendahuluan

### 1.1 Latar Belakang

Log sistem adalah catatan kejadian yang ditulis mesin selama beroperasi. Analisis log otomatis memungkinkan deteksi dini kejadian penting seperti kegagalan sistem [1], tetapi pesan log berupa teks mentah tak terstruktur yang tidak mudah diubah menjadi masukan jaringan saraf [1]. Pada sistem komputasi berkinerja tinggi (HPC), jumlah baris log mencapai jutaan sehingga pemeriksaan manual tidak praktis. Pendekatan tanpa label menarik karena memodelkan perilaku dari data teks kejadian itu sendiri [2]. Penambangan data cocok untuk masalah ini karena dapat mengelompokkan urutan kejadian yang mirip dan menemukan kombinasi kejadian yang sering muncul.

### 1.2 Rumusan Masalah

1. Bagaimana mengubah log mentah menjadi urutan kejadian?
2. Apakah embedding LSTM/GRU menghasilkan klaster yang lebih bermakna dibanding representasi non-deep?
3. Pola kejadian apa yang sering mendahului alert?

### 1.3 Tujuan

1. Membangun alur pra-pemrosesan dari log mentah ke urutan kejadian.
2. Membandingkan embedding LSTM/GRU dengan bag-of-events dan TF-IDF+SVD melalui metrik internal dan eksternal.
3. Menambang aturan asosiasi dan pola berurutan sebelum alert serta menguji kestabilannya.

### 1.4 Batasan Masalah

Penelitian memakai satu dataset (BGL), tidak membangun prediksi waktu nyata, memakai label alert hanya untuk pemilihan pada validasi, evaluasi, dan analisis (bukan untuk melatih model atau klaster), serta memakai jendela utama berukuran 20.

### 1.5 Manfaat

Bagi operator sistem, klaster dan pola membantu meringkas log. Bagi peneliti, hasil ini menunjukkan keterbatasan nyata representasi sekuens pada data yang berubah terhadap waktu. Bagi tim, proyek ini menjadi latihan seluruh tahapan penambangan data.

## Bab II Tinjauan Pustaka

### 2.1 Log sistem dan analisis log

Landauer dkk. [1] melakukan tinjauan sistematis tentang deep learning untuk deteksi anomali pada log, mencakup model, mekanisme pra-pemrosesan, teknik deteksi, dan cara evaluasi. Tinjauan itu menekankan bahwa menyandikan data log mentah untuk jaringan saraf bukan hal yang sederhana. Ketidakseimbangan kelas juga menjadi tantangan; Ma dkk. [3] meneliti pengaruh teknik resampling pada pendekatan deteksi anomali log berbasis deep learning.

### 2.2 Penguraian log

Penguraian log mengubah pesan menjadi template, yaitu pola tetap dengan bagian berubah diganti penanda. Drain [4] mengurai log secara daring dengan pohon berkedalaman tetap. Penelitian ini memakai pustaka Drain3 dengan masking angka, alamat heksadesimal, alamat IP, lokasi node, dan path berkas.

### 2.3 LSTM dan GRU

LSTM dan GRU adalah jaringan berulang yang menyimpan keadaan tersembunyi saat membaca urutan. LSTM memiliki sel memori terpisah, sedangkan GRU lebih ringkas. DeepLog [5] memodelkan log sebagai urutan untuk deteksi anomali. Penelitian ini memakai tugas prediksi kejadian berikutnya yang tidak memerlukan label, lalu merata-ratakan keadaan tersembunyi lapisan terakhir sebagai embedding jendela.

### 2.4 Klasterisasi

K-Means membagi data menjadi k kelompok berdasarkan jarak ke pusat. HDBSCAN mencari wilayah padat dan dapat menandai titik sebagai noise. UMAP memproyeksikan data ke dimensi rendah. Silhouette (semakin besar semakin baik), Davies–Bouldin (semakin kecil semakin baik), dan Calinski–Harabasz (semakin besar semakin baik) menilai bentuk klaster. NMI dan ARI membandingkan klaster dengan label. Ma dkk. [6] memakai klasterisasi adaptif untuk deteksi anomali log industri secara semi-terawasi.

### 2.5 Penambangan pola

Itemset adalah himpunan kejadian. Support adalah porsi jendela yang memuat itemset; confidence adalah peluang konsekuen bila antecedent muncul; lift membandingkan confidence dengan peluang dasar. FP-Growth mencari itemset sering tanpa membangkitkan semua kandidat. PrefixSpan mencari subsekuens sering dengan mempertahankan urutan.

### 2.6 Penelitian terkait

| Ref | Peneliti, tahun | Data | Metode | Temuan menurut penulisnya | Relevansi |
|---|---|---|---|---|---|
| [1] | Landauer dkk., 2023 | Studi literatur | Tinjauan sistematis | Banyak arsitektur deep learning; penyandian log tak terstruktur tidak sederhana; tinjauan tidak membandingkan secara kuantitatif | Dasar pilihan pra-pemrosesan dan model |
| [2] | Skopik dkk., 2023 | Log sistem kontrol akses fisik | AECID: parser generator dan deteksi anomali tanpa label, termasuk analisis sekuens | Pembuktian konsep mendeteksi penyalahgunaan kartu | Mendukung pemodelan perilaku tanpa label |
| [3] | Ma dkk., 2025 | Empat dataset log | Perbandingan teknik resampling | Oversampling umumnya lebih baik daripada undersampling dan hybrid | Ketidakseimbangan kelas harus diperhitungkan saat membaca metrik |
| [6] | Ma dkk., 2024 | Tiga dataset populer | AdaLog: klasterisasi adaptif dan model transformer, semi-terawasi | Mengungguli tiga metode semi-terawasi pembanding | Klasterisasi berguna untuk analisis log |
| [7] | Lee dkk., 2023 | HDFS, BGL, Thunderbird | LAnoBERT: BERT masked language model tanpa parser | Lebih baik daripada pembanding tanpa label dan sebanding dengan pembanding terawasi | Alternatif tanpa parser terhadap Drain3 + LSTM |

Hasil pada tabel tersebut tidak dapat dibandingkan langsung dengan penelitian ini karena tugas, pembagian data, dan metriknya berbeda.

## Bab III Metodologi

### 3.1 Alur penelitian

Alur mengikuti kerangka penemuan pengetahuan (KDD): EDA → pra-pemrosesan → penambangan pola → pelatihan model → klasterisasi → evaluasi → aplikasi.

```
Log mentah → Parsing kolom → Template (Drain3) → Jendela ─┬→ Pola sebelum alert
                                                          └→ LSTM/GRU → Embedding → Klaster → Evaluasi → Aplikasi
```

### 3.2 Dataset

Dataset BGL diperoleh dari Loghub [8] melalui Zenodo; log berasal dari superkomputer Blue Gene/L di Lawrence Livermore National Laboratory dan dikaji pertama kali oleh Oliner dan Stearley [9]. Dataset berisi 4.747.963 baris dari 2005-06-03 sampai 2006-01-04. Setiap baris memuat label, timestamp, tanggal, node, waktu rinci, node ulang, tipe, komponen, level, dan pesan bebas. Label `-` berarti non-alert; selain itu adalah tag alert.

Data tergolong **tak terstruktur** karena isi utamanya berupa pesan teks bebas (median 26 karakter, maksimum 838) yang tidak memiliki kolom siap hitung. Jumlah sampel teks (4.747.963 baris; 474.795 jendela) jauh melampaui batas minimum 5.000. Audit menunjukkan data juga **kotor** (`reports/tables/dirty_data_audit.csv`):

| Temuan | Jumlah |
|---|---:|
| Pesan kosong | 34.470 |
| Node tidak jelas (`-`, `NULL`, `UNKNOWN`) | 116.659 |
| Kolom node ulang hilang | 324 |
| Baris dengan karakter non-ASCII | 8 |
| Baris duplikat persis | 4 |
| Jeda waktu lebih dari satu jam | 1.005 |
| Tag alert dengan kurang dari 100 baris | 20 dari 41 |

Tidak ditemukan baris yang gagal diurai (0) maupun timestamp mundur (0).

### 3.3 Pra-pemrosesan

1. Pembersihan ringan: karakter kontrol dibuang, spasi dirapikan, pesan kosong menjadi `<EMPTY>`. Sebanyak 34.474 baris berubah.
2. Drain3 (kedalaman 4, ambang kemiripan 0,4) dengan masking HEX, IP, NODE, HEXW, PATH, dan NUM. Drain3 dijalankan pada pesan unik seluruh aliran tanpa label.
3. Jendela geser berukuran 20 dan langkah 10 pada aliran berurut waktu (`prep_window_diagram.png`).
4. Pembagian kronologis 70%/15%/15% dengan jeda 2 jendela di tiap batas agar tidak ada baris dipakai bersama.
5. Kosakata hanya dari data latih; event jarang atau baru menjadi UNK.

### 3.4 Perancangan model

Arsitektur: Embedding (64 dimensi) → LSTM atau GRU (2 lapis, 128 unit, dropout 0,2) → lapisan Linear. Pelatihan memakai batch 512, maksimum 20 epoch, laju belajar 0,001, pemotongan gradien 1,0, dan early stopping dengan kesabaran 3 pada loss validasi. Jumlah parameter: LSTM 277.937, GRU 220.081. Label alert tidak diberikan ke model.

### 3.5 Skenario pengujian dan metrik

- Model: loss, perplexity, akurasi top-1 dan top-5, serta top-1 pada posisi saat event berubah. Baseline: event terbanyak, bigram, dan mengulang event terakhir. Hasil uji dilaporkan untuk semua jendela dan untuk jendela tanpa UNK.
- Klaster: representasi bag-of-events, TF-IDF+SVD, LSTM, dan GRU. Nilai k dipilih dengan silhouette validasi. Representasi deep dipilih pada validasi: bila selisih silhouette LSTM dan GRU tidak lebih dari 0,01, dipakai NMI tag validasi. Transformasi dan K-Means dilatih hanya pada data latih; uji diulang dengan tiga seed.
- HDBSCAN (min_cluster_size 200) dilatih pada subsampel 100.000 jendela latih berstrata status alert setelah reduksi UMAP.
- Pola: jendela 20 baris tepat sebelum awal gerombolan alert (jeda gerombolan 300 detik) dibandingkan jendela kontrol berjumlah sama yang berjarak minimal 60 menit dari alert.
- Uji kewajaran: label diacak, skor porsi UNK sebagai pembanding skor anomali, dan sensitivitas ukuran jendela.

### 3.6 Lingkungan

Pelatihan model dilakukan pada laptop NVIDIA GeForce RTX 5060 Laptop GPU dengan Python 3.11.9 dan PyTorch 2.11.0+cu128. Pra-pemrosesan, klasterisasi, evaluasi, dan aplikasi berjalan pada CPU dengan Python 3.12.16 dan PyTorch 2.15.0+cpu. Pustaka utama: Drain3, scikit-learn, mlxtend, prefixspan, umap-learn, Streamlit (versi pada `requirements.lock.txt`). Seed 42.

## Bab IV Hasil dan Pembahasan

### 4.1 Eksplorasi data

Baris alert berjumlah 348.460 atau 7,34% dari seluruh baris (`eda_alert_ratio.png`), sehingga kelas sangat tidak seimbang dan akurasi saja akan menyesatkan. Terdapat 41 tag alert dengan sebaran timpang (`eda_alert_tags.png`), sehingga sebagian tag terlalu jarang untuk dinilai.

Alert sangat menggerombol: terbentuk 820 gerombolan dengan median 6 baris dan maksimum 152.183 baris; 99,6% alert berada dalam gerombolan berisi minimal 10 baris (`eda_alert_bursts.png`). Karena itu rasio alert dapat berbeda jauh antar periode (`eda_lines_per_day.png`).

Level pesan bukan label alert: dari 855.501 baris FATAL, 507.103 (59,3%) bukan alert (`eda_level_by_alert.png`). Data memuat 15 komponen (`eda_component.png`), 10 nilai level, dan 69.252 nilai node (`eda_top_nodes.png`); sebagian nilai ganjil berasal dari baris berisi karakter korup. Pesan umumnya pendek (`eda_msg_length.png`), sehingga penyederhanaan menjadi template masuk akal.

### 4.2 Hasil pra-pemrosesan

Dari 358.360 pesan unik terbentuk 396 template; 102 template sudah mencakup 99% baris dan 21 template hanya muncul sekali (`prep_template_frequency.png`, `prep_templates_per_component.png`). Contoh: pesan `instruction cache parity error corrected` menjadi satu template dengan satu ID event. Kosakata berisi 241 entri termasuk PAD dan UNK. Rasio jendela ber-alert tiap split ditampilkan pada `prep_window_alert_ratio.png`.

| Split | Periode | Jendela | Jendela ber-alert | Token UNK |
|---|---|---:|---:|---:|
| Latih | 2005-06-03 – 2005-09-02 | 332.356 | 9,00% | 0,002% |
| Validasi | 2005-09-02 – 2005-11-04 | 71.219 | 6,47% | 2,2% |
| Uji | 2005-11-04 – 2006-01-04 | 71.216 | 8,43% | 60,5% |

Temuan terpenting adalah lonjakan UNK pada data uji (`prep_unk_ratio.png`). Dua template tak dikenal teratas mencakup 62,7% baris UNK pada periode uji (`reports/tables/eval_unk_top_events_test.csv`):

| Template (tidak dikenal) | Baris pada periode uji | Porsi dari baris UNK |
|---|---|---|
| `<NUM> microseconds spent in the rbs signal handler during <NUM> calls. <NUM> microseconds was the maximum time for a single instance of a correctable ddr.` | 135.092 | 31,4% |
| `<NUM> total interrupts. <NUM> critical input interrupts. <NUM> microseconds total spent on critical input interrupts, <NUM> microseconds max time in a critical input interrupt.` | 135.092 | 31,4% |
| `ciod: Received signal <NUM>, code=<NUM>, errno=<NUM>, address=<HEX>` | 39.457 | 9,2% |
| `ciod: Error reading message prefix on CioStream socket to <IP>, <*> <*> <*> <*>` | 28.802 | 6,7% |
| `Kernel detected <NUM> integer alignment exceptions (<NUM>) iar <HEX>, dear <HEX> (<NUM>) iar <HEX>, dear <HEX> (<NUM>) iar <HEX>, dear <HEX> (<NUM>) iar <HEX>, dear <HEX> (<NUM>) iar <HEX>, dear <HEX> (<NUM>) iar <HEX>, dear <HEX> (<NUM>) iar <HEX>, dear <HEX> (<NUM>) iar <HEX>, dear <HEX>` | 22.175 | 5,1% |

Interpretasinya, perilaku pencatatan sistem berubah setelah periode latih (concept drift), sehingga hasil pada seluruh data uji harus dibaca bersama hasil tanpa UNK (25.356 jendela, 1.056 di antaranya ber-alert).

### 4.3 Penambangan pola

Dari 820 gerombolan diperoleh 606 jendela pra-alert yang bersih (214 dibuang karena memuat alert sebelumnya) dan 606 jendela kontrol. Tag yang paling sering menyusul adalah KERNMC (247 jendela). Dengan support minimum 0,02, confidence minimum 0,60, dan lift minimum 1,20, ditemukan 196 itemset, 83 aturan (`association_rules.csv`, `pat_support_confidence.png`, `pat_top_rules_lift.png`), dan 293 pola berurutan (`sequential_patterns_prealert.csv`, `pat_top_seq_patterns.png`).

| Isi jendela (antecedent) | Support | Confidence | Lift |
|---|---|---|---|
| `MidplaneSwitchController performing bit sparing on <NODE> bit <NUM>` + `total of <NUM> ddr error(s) detected and corrected` | 4,2% | 100% | 2,0 |
| `MidplaneSwitchController performing bit sparing on <NODE> bit <NUM>` + `CE sym <NUM>, at <HEX>, mask <HEX>` + `total of <NUM> ddr error(s) detected and corrected` | 4,2% | 100% | 2,0 |
| `CE sym <NUM>, at <HEX>, mask <HEX>` + `ddr: activating redundant bit steering: rank=<NUM> symbol=<NUM>` | 4,1% | 100% | 2,0 |
| `MidplaneSwitchController performing bit sparing on <NODE> bit <NUM>` + `<NUM> ddr errors(s) detected and corrected on rank <NUM>, symbol <NUM>, bit <NUM>` + `total of <NUM> ddr error(s) detected and corrected` | 3,5% | 100% | 2,0 |
| `MidplaneSwitchController performing bit sparing on <NODE> bit <NUM>` + `<NUM> ddr errors(s) detected and corrected on rank <NUM>, symbol <NUM>, bit <NUM>` + `CE sym <NUM>, at <HEX>, mask <HEX>` | 3,5% | 100% | 2,0 |

Aturan teratas didominasi pesan koreksi galat memori. Aturan pertama memiliki confidence 100% dan lift 2,0 (nilai maksimum pada data seimbang), tetapi hanya mencakup 8,4% jendela pra-alert. Artinya presisinya tinggi pada kasus yang tercakup, namun sebagian besar gerombolan alert tidak didahului pola ini.

| Urutan event | Support pra-alert | Support kontrol |
|---|---|---|
| `<NUM> ddr errors(s) detected and corrected on rank <NUM>, symbol <NUM>, bit <NUM>` → `<NUM> ddr errors(s) detected and corrected on rank <NUM>, symbol <NUM>, bit <NUM>` → `total of <NUM> ddr error(s) detected and corrected` → `total of <NUM> ddr error(s) detected and corrected` | 11,4% | 0,0% |
| `<NUM> ddr errors(s) detected and corrected on rank <NUM>, symbol <NUM>, bit <NUM>` → `<NUM> ddr errors(s) detected and corrected on rank <NUM>, symbol <NUM>, bit <NUM>` → `total of <NUM> ddr error(s) detected and corrected` → `CE sym <NUM>, at <HEX>, mask <HEX>` → `total of <NUM> ddr error(s) detected and corrected` | 10,9% | 0,0% |
| `<NUM> ddr errors(s) detected and corrected on rank <NUM>, symbol <NUM>, bit <NUM>` → `<NUM> ddr errors(s) detected and corrected on rank <NUM>, symbol <NUM>, bit <NUM>` → `CE sym <NUM>, at <HEX>, mask <HEX>` → `total of <NUM> ddr error(s) detected and corrected` → `total of <NUM> ddr error(s) detected and corrected` | 10,7% | 0,0% |
| `<NUM> ddr errors(s) detected and corrected on rank <NUM>, symbol <NUM>, bit <NUM>` → `CE sym <NUM>, at <HEX>, mask <HEX>` → `<NUM> ddr errors(s) detected and corrected on rank <NUM>, symbol <NUM>, bit <NUM>` → `total of <NUM> ddr error(s) detected and corrected` → `total of <NUM> ddr error(s) detected and corrected` | 10,2% | 0,0% |
| `<NUM> torus receiver <*> input pipe error(s) (dcr <HEX>) detected and corrected` → `<NUM> tree receiver <NUM> in re-synch state event(s) (dcr <HEX>) detected` | 9,9% | 0,0% |

Pola berurutan teratas muncul pada 11,4% jendela pra-alert dan 0,0% jendela kontrol.

**Kestabilan.** Saat kontrol diambil ulang, 16 dari 20 aturan teratas tetap berada di 20 teratas dan 20 ditemukan kembali. Dengan kontrol yang disamakan bulannya, median lift 20 aturan teratas adalah 2,00. Saat aturan ditambang pada periode awal dan diuji pada periode akhir, median lift turun menjadi 1,77 dan 60% aturan memenuhi ambang. Pola dengan demikian bertahan sebagian terhadap waktu. Hanya 10% aturan teratas yang memuat template berlevel error. Pola adalah asosiasi, bukan hubungan sebab-akibat.

### 4.4 Pelatihan model

LSTM berlatih 12 epoch (terbaik epoch 9, 98,2 detik) dan GRU 10 epoch (terbaik epoch 7, 54,0 detik) pada NVIDIA GeForce RTX 5060 Laptop GPU (`dl_loss_curves.png`). Loss validasi LSTM 0,371 lebih rendah daripada GRU 0,411, sehingga LSTM dipakai pada aplikasi.

| Model | Top-1 (semua) | Top-1 saat berubah (semua) | Top-1 (tanpa UNK) | Top-1 saat berubah (tanpa UNK) |
|---|---|---|---|---|
| LSTM | 95,8% | 31,7% | 96,0% | 45,0% |
| GRU | 96,0% | 32,7% | 96,0% | 46,3% |
| Bigram | 96,3% | 18,7% | 95,4% | 30,1% |
| Ulang event terakhir | 95,8% | 0,0% | 94,3% | 0,0% |

(`dl_model_comparison.csv`, `eval_dl_vs_baselines.png`). Pada semua jendela uji, bigram (96,3%) lebih tinggi daripada LSTM (95,8%) dan GRU (96,0%). Pada jendela tanpa UNK, kedua model sedikit melampaui bigram (96,0% dan 96,0% dibanding 95,4%). Karena mengulang event terakhir saja sudah mencapai 95,8%, top-1 biasa sebagian besar mencerminkan pengulangan. Keunggulan model terlihat pada posisi saat event berubah: pada data tanpa UNK, LSTM 45,0% dan GRU 46,3% dibanding bigram 30,1%. Loss uji LSTM 0,595 (perplexity 1,813) dan GRU 0,712.

### 4.5 Klasterisasi

Nilai k dipilih dengan silhouette validasi (`clu_k_sweep.png`, `clustering_k_sweep.csv`):

| Representasi | k | Silhouette validasi | NMI tag validasi |
|---|---|---|---|
| Bag-of-events | 24 | 0,696 | 0,090 |
| TF-IDF+SVD | 24 | 0,732 | 0,090 |
| LSTM | 48 | 0,669 | 0,141 |
| GRU | 32 | 0,673 | 0,129 |

Selisih silhouette validasi LSTM dan GRU kecil sehingga LSTM dipilih melalui NMI tag validasi. Hasil data uji (`clustering_metrics.csv`, `clu_representation_comparison.png`):

| Representasi | k | Silhouette | Davies–Bouldin | Calinski–Harabasz | NMI tag | ARI tag | Purity |
|---|---|---|---|---|---|---|---|
| Bag-of-events | 24 | 0,829 | 0,850 | 2.408 | 0,041 | -0,078 | 91,6% |
| TF-IDF+SVD | 24 | 0,891 | 0,453 | 5.766 | 0,036 | -0,083 | 91,6% |
| LSTM | 48 | 0,847 | 1,001 | 5.163 | 0,096 | -0,046 | 92,3% |
| GRU | 32 | 0,810 | 1,165 | 4.263 | 0,079 | -0,034 | 91,6% |

Embedding LSTM memberi NMI tag tertinggi (0,096), diikuti GRU (0,079), sedangkan TF-IDF+SVD unggul pada silhouette (0,891) dan Davies–Bouldin (0,453). Bentuk klaster yang rapi dengan demikian tidak menjamin kesesuaian dengan alert. Perbandingan ini perlu dibaca hati-hati: jumlah klaster berbeda antar representasi, dan k LSTM sama dengan nilai terbesar yang dicoba (48).

HDBSCAN pada embedding LSTM menghasilkan 113 klaster dengan noise 21,46%, silhouette 0,679, dan NMI tag 0,035, sehingga tidak lebih baik daripada K-Means untuk kesesuaian tag.

Pada data uji, 23 klaster LSTM terisi (`cluster_profiles.csv`, `clu_cluster_alert_rate.png`, `clu_confusion_tag_vs_cluster.png`). Contoh: klaster 38 berisi 518 jendela dengan rasio alert 100,0% (didominasi penghentian kernel); klaster 30 berisi 9.307 jendela dengan rasio alert 0,0%; klaster 34 berisi 43.870 jendela dengan rasio alert 11,1% dan porsi UNK 96,8%. Peta UMAP (`clu_umap_clusters.png`, `clu_umap_alerts.png`) hanya alat visual; jarak pada peta tidak dipakai sebagai metrik.

### 4.6 Evaluasi

Rata-rata dan simpangan baku tiga seed (label alert biner):

| Representasi | NMI alert (rata-rata ± SD) | ARI alert (rata-rata ± SD) |
|---|---|---|
| Bag-of-events | 0,033 ± 0,000 | -0,074 ± 0,001 |
| TF-IDF+SVD | 0,033 ± 0,000 | -0,077 ± 0,000 |
| LSTM | 0,048 ± 0,008 | -0,057 ± 0,017 |
| GRU | 0,046 ± 0,011 | -0,034 ± 0,002 |

NMI tag tertinggi dengan label diacak hanya 0,0019, sehingga kesesuaian yang teramati bukan kebetulan murni, tetapi tetap kecil. ARI bernilai negatif. Purity LSTM 92,3% harus dibandingkan dengan 91,6% yang diperoleh bila semua jendela dianggap satu klaster.

**Skor anomali dari loss** (`eval_loss_alert_vs_normal.png`, `eval_overview.png`):

| Skor | Data | Jendela | AUROC | Average precision | Rasio dasar |
|---|---|---|---|---|---|
| Loss LSTM | validasi | semua | 0,475 | 0,089 | 0,065 |
| Loss GRU | validasi | semua | 0,414 | 0,074 | 0,065 |
| Porsi UNK saja | validasi | semua | 0,502 | 0,065 | 0,065 |
| Loss LSTM | validasi | tanpa UNK | 0,472 | 0,090 | 0,064 |
| Loss GRU | validasi | tanpa UNK | 0,407 | 0,074 | 0,064 |
| Loss LSTM | uji | semua | 0,583 | 0,102 | 0,084 |
| Loss GRU | uji | semua | 0,587 | 0,105 | 0,084 |
| Porsi UNK saja | uji | semua | 0,591 | 0,101 | 0,084 |
| Loss LSTM | uji | tanpa UNK | 0,464 | 0,046 | 0,042 |
| Loss GRU | uji | tanpa UNK | 0,446 | 0,045 | 0,042 |

Pada seluruh data uji, AUROC loss LSTM 0,583 hampir sama dengan skor porsi UNK saja (0,591). Pada jendela tanpa UNK nilainya 0,464, di bawah tebakan acak. Loss model dengan demikian bukan detektor alert.

**Sensitivitas ukuran jendela** (subsampel, NMI tag data uji, rata-rata ± SD tiga seed; `eval_window_size_sensitivity.csv`):

| Ukuran jendela | Bag-of-events | TF-IDF+SVD | LSTM |
|---|---|---|---|
| 10 | 0,038 ± 0,001 | 0,038 ± 0,000 | 0,073 ± 0,022 |
| 20 | 0,039 ± 0,003 | 0,037 ± 0,000 | 0,077 ± 0,021 |
| 40 | 0,037 ± 0,000 | 0,042 ± 0,006 | 0,063 ± 0,025 |

Rata-rata LSTM tetap lebih tinggi pada ketiga ukuran, tetapi simpangan bakunya besar sehingga keunggulannya tidak kokoh.

### 4.7 Analisis hasil

**Yang berhasil.** Tag KERNTERM terpisah sangat baik: recall 0,985 dan precision 0,988 pada klaster 38. Contoh: jendela 410144 berisi pesan `rts: kernel terminated for reason <NUM>` masuk klaster tersebut. Jendela normal 403579 (`iar <*> dear <*>`) masuk klaster 30 yang tidak memuat alert.

**Yang gagal.** Hanya 1 klaster yang mayoritas alert, memuat 518 dari 6.005 jendela ber-alert (8,6%). Jendela 404338 (KERNMC, berisi koreksi galat memori) masuk klaster 43 yang rasio alertnya 3,8%. Jendela 421598 (APPSEV, seluruhnya UNK) masuk klaster 34. Tag KERNMC (F1 0,031), APPRES (F1 0,014), dan APPTO (F1 0,009) terpisah buruk; recall APPTO sebesar 1,000 bersifat semu karena semua jendelanya masuk klaster besar yang isinya campur.

**Klaster campuran.** Klaster 20 (25,9% alert) berisi kegagalan login `ciod`, klaster 24 (12,3%) berisi kegagalan memuat program, dan klaster 34 (11,1%) didominasi UNK (`eval_mixed_clusters.csv`).

**Validasi dibanding uji.** NMI tag LSTM turun dari 0,141 (validasi) menjadi 0,096 (uji), bersamaan dengan perubahan rasio alert (6,47% → 8,43%) dan lonjakan UNK (2,2% → 60,5%). Silhouette uji yang lebih tinggi daripada validasi diduga akibat banyaknya jendela UNK yang identik; dugaan ini belum diuji langsung.

### 4.8 Implementasi aplikasi

Aplikasi Streamlit (`app/streamlit_app.py`) berjalan lokal pada CPU hanya dengan berkas yang ada di repositori. Template hanya dicocokkan, tidak dipelajari ulang.

| Halaman | Fungsi | Gambar |
|---|---|---|
| Ringkasan | Fakta dataset, alur, dan hasil utama | `app_ringkasan.png` |
| Eksplorasi Data | Memilih gambar EDA | `app_eda.png` |
| Penjelajah Klaster | Peta UMAP dan profil klaster | `app_klaster.png` |
| Pola | Tabel aturan dan pola berurutan dengan filter | `app_pola.png` |
| Coba Model | Contoh data uji atau log tempelan → template, klaster, pola cocok | `app_coba_model.png`, `app_coba_model_hasil.png` |
| Tentang & Batasan | Keterbatasan, referensi, tim | `app_tentang.png` |

Cara memakai: pasang dependensi, jalankan `streamlit run app/streamlit_app.py`, lalu pilih halaman di sisi kiri.

## Bab V Penutup

### 5.1 Kesimpulan

1. Log mentah dapat diubah menjadi urutan kejadian: 4.747.963 baris menjadi 396 template dan 474.795 jendela. Namun kosakata dari periode latih tidak mencakup periode uji (60,5% token UNK).
2. Embedding LSTM memberi NMI tag lebih tinggi (0,096) daripada bag-of-events (0,041) dan TF-IDF+SVD (0,036), tetapi lebih rendah pada silhouette daripada TF-IDF+SVD. Keunggulan tersebut lemah dan dipengaruhi seed serta perbedaan k.
3. Kombinasi pesan koreksi galat memori sering mendahului alert (83 aturan; aturan teratas lift 2,0), dengan cakupan rendah (8,4%).

Hasil ini menunjukkan asosiasi antara klaster atau pola dan alert, bukan kemampuan memprediksi kegagalan.

### 5.2 Keterbatasan

Concept drift berat; Drain3 dilatih pada seluruh aliran tanpa label; pembagian kronologis dengan alert menggerombol; label berasal dari sistem era 2005; jendela mencampur banyak node; satu dataset; tanpa pencarian hyperparameter berskala besar dan satu seed pelatihan; k antar representasi berbeda dan k LSTM berada di batas atas rentang; embedding tidak dijamin stabil antar pelatihan; cakupan pola rendah.

### 5.3 Saran

1. Memperbarui template dan kosakata secara berkala atau merepresentasikan pesan baru dari teksnya.
2. Membentuk jendela per node dan memperluas rentang k.
3. Menguji dataset log kedua dengan beberapa seed pelatihan.

## Daftar Pustaka

[1] M. Landauer, S. Onder, F. Skopik, and M. Wurzenberger, "Deep learning for anomaly detection in log data: A survey," *Machine Learning with Applications*, vol. 12, Art. no. 100470, Jun. 2023, doi: 10.1016/j.mlwa.2023.100470.

[2] F. Skopik, M. Wurzenberger, G. Höld, M. Landauer, and W. Kuhn, "Behavior-based anomaly detection in log data of physical access control systems," *IEEE Trans. Dependable Secure Comput.*, vol. 20, no. 4, pp. 3158–3175, Jul. 2023, doi: 10.1109/TDSC.2022.3197265.

[3] X. Ma, H. Zou, P. He, J. Keung, Y. Li, X. Yu, and F. Sarro, "On the influence of data resampling for deep learning-based log anomaly detection: Insights and recommendations," *IEEE Trans. Softw. Eng.*, vol. 51, no. 1, pp. 243–261, Jan. 2025, doi: 10.1109/TSE.2024.3513413.

[4] P. He, J. Zhu, Z. Zheng, and M. R. Lyu, "Drain: An online log parsing approach with fixed depth tree," in *Proc. IEEE Int. Conf. Web Services (ICWS)*, 2017, pp. 33–40, doi: 10.1109/ICWS.2017.13.

[5] M. Du, F. Li, G. Zheng, and V. Srikumar, "DeepLog: Anomaly detection and diagnosis from system logs through deep learning," in *Proc. ACM SIGSAC Conf. Computer and Communications Security (CCS)*, 2017, pp. 1285–1298, doi: 10.1145/3133956.3134015.

[6] X. Ma, J. Keung, P. He, Y. Xiao, X. Yu, and Y. Li, "A semisupervised approach for industrial anomaly detection via self-adaptive clustering," *IEEE Trans. Ind. Informat.*, vol. 20, no. 2, pp. 1687–1697, Feb. 2024, doi: 10.1109/TII.2023.3280246.

[7] Y. Lee, J. Kim, and P. Kang, "LAnoBERT: System log anomaly detection based on BERT masked language model," *Applied Soft Computing*, vol. 146, Art. no. 110689, Oct. 2023, doi: 10.1016/j.asoc.2023.110689.

[8] J. Zhu, S. He, P. He, J. Liu, and M. R. Lyu, "Loghub: A large collection of system log datasets for AI-driven log analytics," in *Proc. IEEE Int. Symp. Softw. Reliab. Eng. (ISSRE)*, 2023, pp. 355–366, doi: 10.1109/ISSRE59848.2023.00071.

[9] A. Oliner and J. Stearley, "What supercomputers say: A study of five system logs," in *Proc. IEEE/IFIP Int. Conf. Dependable Syst. Netw. (DSN)*, 2007, pp. 575–584, doi: 10.1109/DSN.2007.103.

## Lampiran

**A. Pembagian tugas anggota:** lihat `docs/defense-pack-id.md`. [ISI: nama anggota]

**B. Repositori dan cara menjalankan:** https://github.com/DM-FP26/bgl-log-mining

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e . --no-deps
streamlit run app/streamlit_app.py
```

**C. Struktur proyek:** `src/bgllog/` (paket), `scripts/` (tahap S01–S09), `app/` (aplikasi), `configs/`, `artifacts/`, `reports/`, `tests/`, `docs/`.

**D. Tabel dan gambar tambahan:** lihat `reports/FIGURES-INDEX.md` dan `reports/tables/`.
