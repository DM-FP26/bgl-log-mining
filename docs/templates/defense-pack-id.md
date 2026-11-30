# Paket Persiapan Presentasi dan Tanya Jawab (Bahasa Indonesia)

Tujuan: setiap anggota bisa menjelaskan bagiannya dengan percaya diri dan menjawab pertanyaan dosen. Jangan menghafal angka; pahami alurnya, angka bisa dilihat di laporan.

## Cara memakai paket ini

1. Baca "Cerita proyek dalam 60 detik" sampai bisa menceritakannya tanpa membaca.
2. Baca kartu peran milikmu dan kamus konsep.
3. Latihan bicara 2 menit tentang bagianmu, 3 kali, ke teman satu tim.
4. Latihan tanya jawab dengan `docs/mock-viva.md`: satu orang bertanya, yang lain menjawab bergantian.
5. Jangan menebak jawaban. Pakai naskah "kalau tidak tahu" di bagian akhir.

## Cerita proyek dalam 60 detik

Superkomputer Blue Gene/L mencatat setiap kejadian ke dalam log, jutaan baris teks yang berantakan. Kami mengambil {{n_lines}} baris log itu dari Loghub, lalu mengubah teksnya menjadi urutan kejadian: baris yang mirip dikelompokkan menjadi satu "template" ({{n_templates}} template). Urutan kejadian dipotong menjadi jendela berisi {{window_size}} kejadian. Model LSTM dan GRU dilatih menebak kejadian berikutnya, dan "ingatan" internalnya dipakai sebagai sidik jari tiap jendela. Sidik jari LSTM kami klasterkan dengan K-Means (k = {{lstm_k}}), dibandingkan dengan cara tanpa deep learning, dan dicek dengan label alert asli. Embedding LSTM paling cocok dengan tag alert, tetapi kecocokannya lemah (NMI {{lstm_nmi}}). Kami juga menambang pola yang sering muncul sebelum alert, lalu membuat aplikasi Streamlit untuk mencobanya.

## Pembagian peran

| Anggota | Peran saat presentasi | Bagian yang wajib dikuasai |
|---|---|---|
| Nafi (Ketua) | Alur end-to-end, tanya jawab teknis | Arsitektur, rancangan model, hasil akhir |
| [ISI: nama] (Pelatihan) | Pelatihan model | LSTM/GRU, kurva loss, GPU dan kenapa dipakai |
| [ISI: nama] (Data) | Data dan pra-pemrosesan | Dataset BGL, EDA, data kotor, Drain3, jendela |
| [ISI: nama] (Pola dan klaster) | Pola dan klaster | FP-Growth, aturan, K-Means/HDBSCAN, profil klaster |
| [ISI: nama] (Evaluasi dan demo) | Evaluasi dan demo | Metrik, hasil uji, aplikasi, kesimpulan dan keterbatasan |

## Kamus konsep (penjelasan sederhana)

| Istilah | Penjelasan sederhana |
|---|---|
| Log | Catatan harian mesin: tiap kejadian satu baris teks |
| BGL (Blue Gene/L) | Superkomputer di Lawrence Livermore National Laboratory; lognya dipublikasikan untuk penelitian |
| Alert / non-alert | Kolom pertama log: `-` berarti bukan alert, selain itu alert dengan kode kategori |
| Data tak terstruktur | Teks bebas tanpa kolom rapi yang siap dihitung; harus diolah dulu |
| Template (Drain3) | "Cetakan kalimat": angka dan ID diganti penanda sehingga kalimat mirip menjadi satu jenis kejadian |
| Jendela (window) | Potongan {{window_size}} kejadian berturut-turut, seperti satu halaman cerita |
| UNK | Kejadian yang tidak ada di kamus data latih, seperti kata asing |
| Concept drift | Perilaku data berubah seiring waktu |
| LSTM / GRU | Jaringan saraf yang membaca urutan dan mengingat konteks; GRU versi lebih ringkas |
| Prediksi kejadian berikutnya | Tugas latihan: diberi awal urutan, tebak kejadian selanjutnya; tidak butuh label |
| Embedding | Deretan angka yang menjadi "sidik jari" satu jendela |
| Klasterisasi | Mengelompokkan jendela yang sidik jarinya mirip, tanpa diberi tahu kelompok yang benar |
| K-Means / HDBSCAN | K-Means membagi ke k kelompok; HDBSCAN mencari kelompok padat dan boleh menandai noise |
| UMAP | Cara menggambar data berdimensi tinggi menjadi peta 2D |
| Silhouette | Seberapa jelas klaster terpisah (−1 sampai 1, makin besar makin baik) |
| Davies–Bouldin | Seberapa tumpang tindih klaster (makin kecil makin baik) |
| NMI / ARI | Kecocokan klaster dengan label asli (sekitar 0 = kebetulan, 1 = sama persis) |
| Purity | Porsi jendela yang sesuai label mayoritas klasternya |
| AUROC | Peluang skor jendela alert lebih tinggi daripada jendela normal (0,5 = tebak acak) |
| Support / confidence / lift | Seberapa sering pola muncul / seberapa sering diikuti alert / berapa kali di atas peluang dasar |
| Split kronologis | Latih dari waktu paling awal, uji dari waktu paling akhir, supaya masa depan tidak bocor |
| Baseline | Cara sederhana sebagai pembanding; kalau model canggih tidak lebih baik, itu juga temuan |

## Kartu peran

### Kartu: Ketua (Nafi)
- Alur: EDA → pra-pemrosesan → pola → model → klaster → evaluasi → aplikasi
- Pilihan utama: BGL, model tanpa label, LSTM/GRU, split kronologis
- Hasil utama: NMI tag LSTM {{lstm_nmi}} vs bag-of-events {{bow_nmi}}; {{n_rules}} aturan sebelum alert; model setara baseline pada top-1
- Keterbatasan terbesar: concept drift, {{unk_test}} token data uji tidak dikenal
- Kolaborasi: pelatihan di laptop GPU teman, sisanya di CPU
- **T:** Kenapa tidak klasifikasi saja karena ada label? **J:** Tujuan kami memahami struktur dan pola tanpa bergantung pada label; label dipakai untuk memeriksa apakah klaster bermakna.
- **T:** Apa kontribusi utama proyek? **J:** Alur lengkap dari log mentah ke klaster dan pola yang bisa dijelaskan, dengan perbandingan jujur terhadap baseline, plus aplikasi demo.
- **T:** Kalau diulang, apa yang diubah? **J:** Menangani event baru, membentuk jendela per node, memperluas rentang k, dan menguji beberapa seed pelatihan.

### Kartu: Pelatihan model
- Tugas model: menebak kejadian berikutnya di setiap posisi jendela
- Arsitektur: Embedding ({{cfg_embed_dim}}) → LSTM/GRU ({{cfg_num_layers}} lapis, hidden {{cfg_hidden_dim}}) → Linear
- Latih dengan data latih, early stopping pada validasi, uji hanya untuk pelaporan
- Top-1 semua jendela uji: LSTM {{lstm_test_top1}}, GRU {{gru_test_top1}}, bigram {{bigram_test_top1}}; tanpa UNK: {{lstm_test_unk_free_top1}}, {{gru_test_unk_free_top1}}, {{bigram_test_unk_free_top1}}
- GPU {{train_gpu}} dipakai untuk mempercepat: LSTM {{lstm_seconds}} detik, GRU {{gru_seconds}} detik; hasil dikirim lewat GitHub
- **T:** Kenapa LSTM dan GRU? **J:** Keduanya standar untuk urutan; GRU lebih ringan ({{gru_params}} vs {{lstm_params}} parameter). LSTM menang pada loss validasi ({{lstm_val_loss}} vs {{gru_val_loss}}), top-1 uji GRU sedikit lebih tinggi.
- **T:** Apa itu early stopping? **J:** Pelatihan berhenti saat loss validasi tidak membaik lagi supaya model tidak menghafal data latih.
- **T:** Apakah model melihat label alert saat belajar? **J:** Tidak. Hanya urutan kejadian.

### Kartu: Data dan pra-pemrosesan
- BGL dari Loghub, {{n_lines}} baris, {{alert_ratio}} alert
- Kotor: {{empty_content}} pesan kosong, {{node_is_dash_null_or_unknown}} baris tanpa node jelas, {{fatal_not_alert_ratio}} baris FATAL bukan alert
- Drain3: baris mirip → satu template; {{n_templates}} template
- Jendela {{window_size}}, geser {{window_step}}; split kronologis {{split_train}}/{{split_val}}/{{split_test}}
- Kamus hanya dari data latih supaya tidak bocor
- **T:** Apa yang dibersihkan? **J:** Karakter kontrol, spasi berlebih, pesan kosong diberi penanda; tidak ada baris yang dibuang ({{malformed_lines}} baris gagal diurai).
- **T:** Kenapa jendela {{window_size}}? **J:** Cukup panjang untuk konteks dan cukup pendek untuk spesifik; pada ukuran 10/20/40 NMI tag LSTM {{sens_lstm_10}} / {{sens_lstm_20}} / {{sens_lstm_40}}, jadi urutan rata-ratanya tetap, walaupun variasinya besar.
- **T:** Kenapa tidak diacak saat membagi data? **J:** Urutan waktu penting; acak membuat jendela tumpang tindih bocor ke data uji.

### Kartu: Pola dan klaster
- Pola: FP-Growth dan aturan asosiasi pada {{n_prealert_windows}} jendela sebelum alert vs {{n_control_windows}} jendela kontrol; PrefixSpan untuk urutan
- Klaster: K-Means (utama), HDBSCAN (eksploratif), k dipilih di validasi
- Pembanding: bag-of-events dan TF-IDF+SVD
- Contoh pola: bit sparing + total koreksi galat ddr; confidence {{rule1_conf}}, lift {{rule1_lift}}, mencakup {{rule1_pre_share}} jendela pra-alert
- Contoh klaster: klaster 38, {{c38_size}} jendela, {{c38_alert}} ber-alert (kernel dihentikan)
- **T:** Bagaimana memilih k? **J:** Beberapa k dicoba, silhouette validasi tertinggi dipilih; k LSTM = {{lstm_k}}, yaitu batas atas rentang, dan itu kami akui sebagai keterbatasan.
- **T:** Apa arti lift {{rule1_lift}}? **J:** Confidence aturan itu dua kali peluang dasar 50% pada data seimbang; itu nilai maksimum dan bukan peluang di dunia nyata.
- **T:** Apakah klasternya bermakna? **J:** Sebagian: NMI {{lstm_nmi}} jauh di atas label acak ({{shuffled_nmi_max}}) tetapi tetap lemah.

### Kartu: Evaluasi dan demo
- Metrik internal (silhouette, DB, CH) dan eksternal (NMI, ARI) pada data uji
- 3 seed, LSTM: NMI alert {{lstm_seed_nmi}}, ARI {{lstm_seed_ari}}
- Label diacak: NMI paling tinggi {{shuffled_nmi_max}}
- Demo Streamlit: urutan klik di `docs/notes/S08-app.md`
- Keterbatasan: concept drift, kecocokan klaster lemah, loss bukan detektor alert, cakupan pola rendah, satu dataset
- **T:** Kenapa hasil validasi dan uji berbeda? **J:** Periode uji berbeda: token UNK {{unk_val}} → {{unk_test}} dan rasio alert {{alert_val}} → {{alert_test}}.
- **T:** Apakah model ini bisa memprediksi kegagalan? **J:** Tidak; AUROC loss pada uji tanpa UNK hanya {{auroc_lstm_test_unk_free}}. Kami hanya menunjukkan asosiasi.
- **T:** Apa yang ditampilkan aplikasi? **J:** Ringkasan, EDA, peta klaster, pola, halaman coba model, dan batasan.

## Tanya jawab umum (tambahan)

1. **Kenapa dataset ini?** Log mentah tak terstruktur, jutaan baris, dari sistem nyata, dipublikasikan dengan paper (Loghub, IEEE ISSRE 2023), bukan dari Kaggle.
2. **Kenapa deep learning di tugas klasterisasi?** Untuk representasi urutan yang menangkap konteks; NMI tag LSTM {{lstm_nmi}}, GRU {{gru_nmi}}, bag-of-events {{bow_nmi}}, TF-IDF+SVD {{tfidf_svd_nmi}}.
3. **Apa peran lima referensi jurnal?** Survei deep learning untuk log [1], pendekatan tanpa label [2], ketidakseimbangan kelas [3], klasterisasi [6], alternatif BERT [7].
4. **Apa itu data kotor di sini?** Pesan kosong ({{empty_content}}), node tidak jelas ({{node_is_dash_null_or_unknown}}), kolom hilang ({{missing_node_repeat_field}}), level yang tidak sejalan dengan label.
5. **Kenapa HDBSCAN tidak dipakai di aplikasi?** Implementasi yang kami pakai tidak punya fungsi prediksi untuk data baru; noise-nya {{hdb_noise}}.
6. **Bagaimana mencegah kebocoran data?** Split kronologis dengan jeda, kamus, scaler, dan klaster hanya dari data latih. Catatan: Drain3 melihat seluruh aliran tanpa label.
7. **Kenapa alert tidak dijadikan target?** Alert jarang dan menggerombol; kami fokus pada struktur dan pola, lalu memakai alert untuk validasi.
8. **Berapa lama pelatihan, perangkat apa?** LSTM {{lstm_seconds}} detik dan GRU {{gru_seconds}} detik pada {{train_gpu}}; seed {{seed}}.
9. **Apa kelemahan terbesar?** Concept drift: {{unk_test}} token data uji tidak dikenal.
10. **Apa langkah lanjutan?** Pembaruan template/kamus berkala, jendela per node, dataset kedua.

## Kalau tidak tahu jawabannya

Jangan menebak. Ucapkan: "Untuk detail bagian itu, saya ingin memastikan jawabannya benar. Secara garis besar yang kami lakukan adalah (satu kalimat tentang bagian itu), dan detailnya ada di laporan Bab (nomor bab). Boleh saya teruskan ke rekan saya yang mengerjakannya?"

| Bagian | Satu kalimat | Bab |
|---|---|---|
| Data | Log mentah diubah menjadi urutan jenis kejadian | 3.2–3.3, 4.1–4.2 |
| Model | Model belajar menebak kejadian berikutnya tanpa label | 3.4, 4.4 |
| Pola dan klaster | Jendela mirip dikelompokkan dan pola sebelum alert ditambang | 4.3, 4.5 |
| Evaluasi | Hasil diuji pada periode terakhir dan dibandingkan dengan baseline | 4.6–4.7 |

## Tips cepat

- Mulai jawaban dengan satu kalimat inti, baru detail.
- Gunakan analogi dari kamus konsep.
- Kalau ditanya angka, sebut angkanya dan arti sederhananya.
- Jangan membela hasil yang lemah; jelaskan kenapa temuan itu tetap valid.
