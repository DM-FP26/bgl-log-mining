# Klasterisasi dan Penambangan Pola pada Log Sistem Superkomputer Blue Gene/L Menggunakan Embedding LSTM/GRU

Mata kuliah: Data Mining · Final Project (FP)
Kelompok: [ISI: nomor kelompok] · Anggota: [ISI: lima nama dan NRP]
Dosen pengampu: [ISI: nama dosen] · Departemen Informatika · Tahun 2026

## Abstrak

Log sistem superkomputer berukuran besar dan berupa teks tak terstruktur sehingga sulit diperiksa secara manual. Penelitian ini mengolah {{n_lines}} baris log mentah Blue Gene/L (BGL) menjadi {{n_templates}} jenis kejadian dengan Drain3, lalu membentuk {{n_windows}} jendela berisi {{window_size}} kejadian. Model LSTM dan GRU dilatih menebak kejadian berikutnya, dan keadaan tersembunyinya dipakai sebagai embedding yang diklasterkan dengan K-Means serta HDBSCAN. Pola sebelum alert ditambang dengan FP-Growth dan PrefixSpan. Pada data uji, embedding LSTM memberi NMI terhadap tag alert tertinggi di antara K-Means, yaitu {{lstm_nmi}}, dibanding {{bow_nmi}} untuk bag-of-events, tetapi kesesuaian tersebut tetap lemah. Silhouette tertinggi diperoleh TF-IDF+SVD ({{tfidf_svd_silhouette}}). Akurasi top-1 LSTM ({{lstm_test_top1}}) tidak melampaui baseline bigram ({{bigram_test_top1}}) pada seluruh data uji. Ditemukan {{n_rules}} aturan asosiasi, dengan aturan teratas ber-lift {{rule1_lift}} namun hanya mencakup {{rule1_pre_share}} jendela pra-alert. Pergeseran perilaku sistem antara periode latih dan uji menyebabkan {{unk_test}} token data uji tidak dikenal oleh model. Aplikasi Streamlit yang dibangun membantu eksplorasi log, tetapi hasil penelitian ini tidak dapat diklaim mampu memprediksi kegagalan sistem.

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

Penelitian memakai satu dataset (BGL), tidak membangun prediksi waktu nyata, memakai label alert hanya untuk pemilihan pada validasi, evaluasi, dan analisis (bukan untuk melatih model atau klaster), serta memakai jendela utama berukuran {{window_size}}.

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

Dataset BGL diperoleh dari Loghub [8] melalui Zenodo; log berasal dari superkomputer Blue Gene/L di Lawrence Livermore National Laboratory dan dikaji pertama kali oleh Oliner dan Stearley [9]. Dataset berisi {{n_lines}} baris dari {{date_first}} sampai {{date_last}}. Setiap baris memuat label, timestamp, tanggal, node, waktu rinci, node ulang, tipe, komponen, level, dan pesan bebas. Label `-` berarti non-alert; selain itu adalah tag alert.

Data tergolong **tak terstruktur** karena isi utamanya berupa pesan teks bebas (median {{median_chars}} karakter, maksimum {{max_chars}}) yang tidak memiliki kolom siap hitung. Jumlah sampel teks ({{n_lines}} baris; {{n_windows}} jendela) jauh melampaui batas minimum 5.000. Audit menunjukkan data juga **kotor** (`reports/tables/dirty_data_audit.csv`):

| Temuan | Jumlah |
|---|---:|
| Pesan kosong | {{empty_content}} |
| Node tidak jelas (`-`, `NULL`, `UNKNOWN`) | {{node_is_dash_null_or_unknown}} |
| Kolom node ulang hilang | {{missing_node_repeat_field}} |
| Baris dengan karakter non-ASCII | {{non_ascii_lines}} |
| Baris duplikat persis | {{duplicate_lines}} |
| Jeda waktu lebih dari satu jam | {{n_time_gaps_over_1h}} |
| Tag alert dengan kurang dari 100 baris | {{alert_tags_with_fewer_than_100_lines}} dari {{n_distinct_alert_tags}} |

Tidak ditemukan baris yang gagal diurai ({{malformed_lines}}) maupun timestamp mundur ({{timestamps_out_of_order}}).

### 3.3 Pra-pemrosesan

1. Pembersihan ringan: karakter kontrol dibuang, spasi dirapikan, pesan kosong menjadi `<EMPTY>`. Sebanyak {{lines_changed_by_cleaning}} baris berubah.
2. Drain3 (kedalaman {{drain_depth}}, ambang kemiripan {{drain_sim_th}}) dengan masking HEX, IP, NODE, HEXW, PATH, dan NUM. Drain3 dijalankan pada pesan unik seluruh aliran tanpa label.
3. Jendela geser berukuran {{window_size}} dan langkah {{window_step}} pada aliran berurut waktu (`prep_window_diagram.png`).
4. Pembagian kronologis {{split_train}}/{{split_val}}/{{split_test}} dengan jeda {{gap_windows}} jendela di tiap batas agar tidak ada baris dipakai bersama.
5. Kosakata hanya dari data latih; event jarang atau baru menjadi UNK.

### 3.4 Perancangan model

Arsitektur: Embedding ({{cfg_embed_dim}} dimensi) → LSTM atau GRU ({{cfg_num_layers}} lapis, {{cfg_hidden_dim}} unit, dropout {{cfg_dropout}}) → lapisan Linear. Pelatihan memakai batch {{cfg_batch_size}}, maksimum {{cfg_epochs}} epoch, laju belajar {{cfg_lr}}, pemotongan gradien {{cfg_grad_clip}}, dan early stopping dengan kesabaran {{cfg_early_stop_patience}} pada loss validasi. Jumlah parameter: LSTM {{lstm_params}}, GRU {{gru_params}}. Label alert tidak diberikan ke model.

### 3.5 Skenario pengujian dan metrik

- Model: loss, perplexity, akurasi top-1 dan top-5, serta top-1 pada posisi saat event berubah. Baseline: event terbanyak, bigram, dan mengulang event terakhir. Hasil uji dilaporkan untuk semua jendela dan untuk jendela tanpa UNK.
- Klaster: representasi bag-of-events, TF-IDF+SVD, LSTM, dan GRU. Nilai k dipilih dengan silhouette validasi. Representasi deep dipilih pada validasi: bila selisih silhouette LSTM dan GRU tidak lebih dari 0,01, dipakai NMI tag validasi. Transformasi dan K-Means dilatih hanya pada data latih; uji diulang dengan tiga seed.
- HDBSCAN (min_cluster_size {{hdb_min_size}}) dilatih pada subsampel {{hdb_subsample}} jendela latih berstrata status alert setelah reduksi UMAP.
- Pola: jendela {{window_size}} baris tepat sebelum awal gerombolan alert (jeda gerombolan {{burst_gap}} detik) dibandingkan jendela kontrol berjumlah sama yang berjarak minimal {{control_margin}} menit dari alert.
- Uji kewajaran: label diacak, skor porsi UNK sebagai pembanding skor anomali, dan sensitivitas ukuran jendela.

### 3.6 Lingkungan

Pelatihan model dilakukan pada laptop {{train_gpu}} dengan Python {{train_python}} dan PyTorch {{train_torch}}. Pra-pemrosesan, klasterisasi, evaluasi, dan aplikasi berjalan pada CPU dengan Python {{analysis_python}} dan PyTorch {{analysis_torch}}. Pustaka utama: Drain3, scikit-learn, mlxtend, prefixspan, umap-learn, Streamlit (versi pada `requirements.lock.txt`). Seed {{seed}}.

## Bab IV Hasil dan Pembahasan

### 4.1 Eksplorasi data

Baris alert berjumlah {{n_alert_lines}} atau {{alert_ratio}} dari seluruh baris (`eda_alert_ratio.png`), sehingga kelas sangat tidak seimbang dan akurasi saja akan menyesatkan. Terdapat {{n_distinct_alert_tags}} tag alert dengan sebaran timpang (`eda_alert_tags.png`), sehingga sebagian tag terlalu jarang untuk dinilai.

Alert sangat menggerombol: terbentuk {{n_bursts}} gerombolan dengan median {{burst_median}} baris dan maksimum {{burst_max}} baris; {{burst_share10}} alert berada dalam gerombolan berisi minimal 10 baris (`eda_alert_bursts.png`). Karena itu rasio alert dapat berbeda jauh antar periode (`eda_lines_per_day.png`).

Level pesan bukan label alert: dari {{fatal_level_lines}} baris FATAL, {{fatal_level_not_alert}} ({{fatal_not_alert_ratio}}) bukan alert (`eda_level_by_alert.png`). Data memuat {{n_distinct_components}} komponen (`eda_component.png`), {{n_distinct_levels}} nilai level, dan {{n_distinct_nodes}} nilai node (`eda_top_nodes.png`); sebagian nilai ganjil berasal dari baris berisi karakter korup. Pesan umumnya pendek (`eda_msg_length.png`), sehingga penyederhanaan menjadi template masuk akal.

### 4.2 Hasil pra-pemrosesan

Dari {{n_unique_messages}} pesan unik terbentuk {{n_templates}} template; {{templates_covering_99pct_lines}} template sudah mencakup 99% baris dan {{singleton_templates}} template hanya muncul sekali (`prep_template_frequency.png`, `prep_templates_per_component.png`). Contoh: pesan `instruction cache parity error corrected` menjadi satu template dengan satu ID event. Kosakata berisi {{vocab_size_incl_pad_unk}} entri termasuk PAD dan UNK. Rasio jendela ber-alert tiap split ditampilkan pada `prep_window_alert_ratio.png`.

| Split | Periode | Jendela | Jendela ber-alert | Token UNK |
|---|---|---:|---:|---:|
| Latih | {{date_train_first}} – {{date_train_last}} | {{n_train}} | {{alert_train}} | {{unk_train}} |
| Validasi | {{date_val_first}} – {{date_val_last}} | {{n_val}} | {{alert_val}} | {{unk_val}} |
| Uji | {{date_test_first}} – {{date_test_last}} | {{n_test}} | {{alert_test}} | {{unk_test}} |

Temuan terpenting adalah lonjakan UNK pada data uji (`prep_unk_ratio.png`). Dua template tak dikenal teratas mencakup {{unk_top2_share}} baris UNK pada periode uji (`reports/tables/eval_unk_top_events_test.csv`):

{{tabel_unk}}

Interpretasinya, perilaku pencatatan sistem berubah setelah periode latih (concept drift), sehingga hasil pada seluruh data uji harus dibaca bersama hasil tanpa UNK ({{unkfree_test}} jendela, {{unkfree_alert_test}} di antaranya ber-alert).

### 4.3 Penambangan pola

Dari {{n_bursts}} gerombolan diperoleh {{n_prealert_windows}} jendela pra-alert yang bersih ({{dropped_prealert}} dibuang karena memuat alert sebelumnya) dan {{n_control_windows}} jendela kontrol. Tag yang paling sering menyusul adalah {{top_pre_tag}} ({{top_pre_tag_n}} jendela). Dengan support minimum {{pat_min_support}}, confidence minimum {{pat_min_confidence}}, dan lift minimum {{pat_min_lift}}, ditemukan {{n_itemsets}} itemset, {{n_rules}} aturan (`association_rules.csv`, `pat_support_confidence.png`, `pat_top_rules_lift.png`), dan {{n_sequential_patterns}} pola berurutan (`sequential_patterns_prealert.csv`, `pat_top_seq_patterns.png`).

{{tabel_aturan}}

Aturan teratas didominasi pesan koreksi galat memori. Aturan pertama memiliki confidence {{rule1_conf}} dan lift {{rule1_lift}} (nilai maksimum pada data seimbang), tetapi hanya mencakup {{rule1_pre_share}} jendela pra-alert. Artinya presisinya tinggi pada kasus yang tercakup, namun sebagian besar gerombolan alert tidak didahului pola ini.

{{tabel_sekuens}}

Pola berurutan teratas muncul pada {{seq1_pre}} jendela pra-alert dan {{seq1_ctrl}} jendela kontrol.

**Kestabilan.** Saat kontrol diambil ulang, {{stab_top20}} dari 20 aturan teratas tetap berada di 20 teratas dan {{stab_found}} ditemukan kembali. Dengan kontrol yang disamakan bulannya, median lift 20 aturan teratas adalah {{matched_lift}}. Saat aturan ditambang pada periode awal dan diuji pada periode akhir, median lift turun menjadi {{hold_lift}} dan {{hold_share}} aturan memenuhi ambang. Pola dengan demikian bertahan sebagian terhadap waktu. Hanya {{share_error_rules}} aturan teratas yang memuat template berlevel error. Pola adalah asosiasi, bukan hubungan sebab-akibat.

### 4.4 Pelatihan model

LSTM berlatih {{lstm_epochs}} epoch (terbaik epoch {{lstm_best_epoch}}, {{lstm_seconds}} detik) dan GRU {{gru_epochs}} epoch (terbaik epoch {{gru_best_epoch}}, {{gru_seconds}} detik) pada {{train_gpu}} (`dl_loss_curves.png`). Loss validasi LSTM {{lstm_val_loss}} lebih rendah daripada GRU {{gru_val_loss}}, sehingga LSTM dipakai pada aplikasi.

{{tabel_dl}}

(`dl_model_comparison.csv`, `eval_dl_vs_baselines.png`). Pada semua jendela uji, bigram ({{bigram_test_top1}}) lebih tinggi daripada LSTM ({{lstm_test_top1}}) dan GRU ({{gru_test_top1}}). Pada jendela tanpa UNK, kedua model sedikit melampaui bigram ({{lstm_test_unk_free_top1}} dan {{gru_test_unk_free_top1}} dibanding {{bigram_test_unk_free_top1}}). Karena mengulang event terakhir saja sudah mencapai {{repeat_last_test_top1}}, top-1 biasa sebagian besar mencerminkan pengulangan. Keunggulan model terlihat pada posisi saat event berubah: pada data tanpa UNK, LSTM {{lstm_test_unk_free_top1_on_changes}} dan GRU {{gru_test_unk_free_top1_on_changes}} dibanding bigram {{bigram_test_unk_free_top1_on_changes}}. Loss uji LSTM {{lstm_test_loss}} (perplexity {{lstm_test_perplexity}}) dan GRU {{gru_test_loss}}.

### 4.5 Klasterisasi

Nilai k dipilih dengan silhouette validasi (`clu_k_sweep.png`, `clustering_k_sweep.csv`):

{{tabel_klaster_val}}

Selisih silhouette validasi LSTM dan GRU kecil sehingga LSTM dipilih melalui NMI tag validasi. Hasil data uji (`clustering_metrics.csv`, `clu_representation_comparison.png`):

{{tabel_klaster_uji}}

Embedding LSTM memberi NMI tag tertinggi ({{lstm_nmi}}), diikuti GRU ({{gru_nmi}}), sedangkan TF-IDF+SVD unggul pada silhouette ({{tfidf_svd_silhouette}}) dan Davies–Bouldin ({{tfidf_svd_davies_bouldin}}). Bentuk klaster yang rapi dengan demikian tidak menjamin kesesuaian dengan alert. Perbandingan ini perlu dibaca hati-hati: jumlah klaster berbeda antar representasi, dan k LSTM sama dengan nilai terbesar yang dicoba ({{k_max}}).

HDBSCAN pada embedding LSTM menghasilkan {{hdb_k}} klaster dengan noise {{hdb_noise}}, silhouette {{hdb_silhouette}}, dan NMI tag {{hdb_nmi}}, sehingga tidak lebih baik daripada K-Means untuk kesesuaian tag.

Pada data uji, {{n_clusters_used}} klaster LSTM terisi (`cluster_profiles.csv`, `clu_cluster_alert_rate.png`, `clu_confusion_tag_vs_cluster.png`). Contoh: klaster 38 berisi {{c38_size}} jendela dengan rasio alert {{c38_alert}} (didominasi penghentian kernel); klaster 30 berisi {{c30_size}} jendela dengan rasio alert {{c30_alert}}; klaster 34 berisi {{c34_size}} jendela dengan rasio alert {{c34_alert}} dan porsi UNK {{c34_unk}}. Peta UMAP (`clu_umap_clusters.png`, `clu_umap_alerts.png`) hanya alat visual; jarak pada peta tidak dipakai sebagai metrik.

### 4.6 Evaluasi

Rata-rata dan simpangan baku tiga seed (label alert biner):

{{tabel_seed}}

NMI tag tertinggi dengan label diacak hanya {{shuffled_nmi_max}}, sehingga kesesuaian yang teramati bukan kebetulan murni, tetapi tetap kecil. ARI bernilai negatif. Purity LSTM {{lstm_purity}} harus dibandingkan dengan {{majority_purity}} yang diperoleh bila semua jendela dianggap satu klaster.

**Skor anomali dari loss** (`eval_loss_alert_vs_normal.png`, `eval_overview.png`):

{{tabel_anomali}}

Pada seluruh data uji, AUROC loss LSTM {{auroc_lstm_test_all}} hampir sama dengan skor porsi UNK saja ({{auroc_unk_share_only_test_all}}). Pada jendela tanpa UNK nilainya {{auroc_lstm_test_unk_free}}, di bawah tebakan acak. Loss model dengan demikian bukan detektor alert.

**Sensitivitas ukuran jendela** (subsampel, NMI tag data uji, rata-rata ± SD tiga seed; `eval_window_size_sensitivity.csv`):

{{tabel_sensitivitas}}

Rata-rata LSTM tetap lebih tinggi pada ketiga ukuran, tetapi simpangan bakunya besar sehingga keunggulannya tidak kokoh.

### 4.7 Analisis hasil

**Yang berhasil.** Tag KERNTERM terpisah sangat baik: recall {{tag_kernterm_recall}} dan precision {{tag_kernterm_precision}} pada klaster 38. Contoh: jendela 410144 berisi pesan `rts: kernel terminated for reason <NUM>` masuk klaster tersebut. Jendela normal 403579 (`iar <*> dear <*>`) masuk klaster 30 yang tidak memuat alert.

**Yang gagal.** Hanya {{cov_n_mostly_alert_clusters}} klaster yang mayoritas alert, memuat {{cov_alert_windows_in_mostly_alert_clusters}} dari {{cov_alert_windows}} jendela ber-alert ({{cov_share}}). Jendela 404338 (KERNMC, berisi koreksi galat memori) masuk klaster 43 yang rasio alertnya {{c43_alert}}. Jendela 421598 (APPSEV, seluruhnya UNK) masuk klaster 34. Tag KERNMC (F1 {{tag_kernmc_f1}}), APPRES (F1 {{tag_appres_f1}}), dan APPTO (F1 {{tag_appto_f1}}) terpisah buruk; recall APPTO sebesar {{tag_appto_recall}} bersifat semu karena semua jendelanya masuk klaster besar yang isinya campur.

**Klaster campuran.** Klaster 20 ({{c20_alert}} alert) berisi kegagalan login `ciod`, klaster 24 ({{c24_alert}}) berisi kegagalan memuat program, dan klaster 34 ({{c34_alert}}) didominasi UNK (`eval_mixed_clusters.csv`).

**Validasi dibanding uji.** NMI tag LSTM turun dari {{lstm_val_nmi}} (validasi) menjadi {{lstm_nmi}} (uji), bersamaan dengan perubahan rasio alert ({{alert_val}} → {{alert_test}}) dan lonjakan UNK ({{unk_val}} → {{unk_test}}). Silhouette uji yang lebih tinggi daripada validasi diduga akibat banyaknya jendela UNK yang identik; dugaan ini belum diuji langsung.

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

1. Log mentah dapat diubah menjadi urutan kejadian: {{n_lines}} baris menjadi {{n_templates}} template dan {{n_windows}} jendela. Namun kosakata dari periode latih tidak mencakup periode uji ({{unk_test}} token UNK).
2. Embedding LSTM memberi NMI tag lebih tinggi ({{lstm_nmi}}) daripada bag-of-events ({{bow_nmi}}) dan TF-IDF+SVD ({{tfidf_svd_nmi}}), tetapi lebih rendah pada silhouette daripada TF-IDF+SVD. Keunggulan tersebut lemah dan dipengaruhi seed serta perbedaan k.
3. Kombinasi pesan koreksi galat memori sering mendahului alert ({{n_rules}} aturan; aturan teratas lift {{rule1_lift}}), dengan cakupan rendah ({{rule1_pre_share}}).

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
