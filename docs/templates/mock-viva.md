# Latihan tanya jawab (20 pertanyaan sulit)

Angka berasal dari `reports/results.json` dan `reports/tables/`. Jawab dengan kata sendiri.

**1. Header log kalian punya kolom. Kenapa disebut data tak terstruktur?**
Header memang terstruktur, tetapi isi yang dianalisis adalah pesan teks bebas (median {{median_chars}}, maksimum {{max_chars}} karakter). Strukturnya baru kami bentuk lewat Drain3.

**2. Apa bukti datanya kotor padahal baris gagal urai {{malformed_lines}}?**
Kotornya pada isi: {{empty_content}} pesan kosong, {{node_is_dash_null_or_unknown}} baris tanpa node jelas, {{missing_node_repeat_field}} baris kehilangan satu kolom, dan {{non_ascii_lines}} baris berkarakter non-ASCII.

**3. Kenapa tidak memakai level FATAL sebagai label?**
Dari {{fatal_level_lines}} baris FATAL, {{fatal_level_not_alert}} ({{fatal_not_alert_ratio}}) bukan alert, jadi level tidak sama dengan label.

**4. Bagaimana Drain3 bekerja, dan kenapa perlu masking?**
Drain mengelompokkan pesan mirip lewat pohon berkedalaman tetap. Angka, alamat, dan lokasi diganti penanda agar pesan yang hanya beda angka tidak menjadi template berbeda. Hasilnya {{n_templates}} template dari {{n_unique_messages}} pesan unik.

**5. Drain3 dilatih pada seluruh data. Bukankah itu bocor?**
Sebagian ya: pembentukan template melihat periode uji, walaupun tanpa label. Kamus model hanya dari data latih, sehingga event baru tetap menjadi UNK. Ini kami tulis sebagai keterbatasan.

**6. Kenapa split kronologis, bukan acak?**
Jendela bertetangga berbagi baris dan alert menggerombol; split acak menaruh data hampir kembar di latih dan uji sehingga skor tampak lebih baik dari kenyataan.

**7. {{unk_test}} token uji tidak dikenal. Apakah evaluasinya masih berarti?**
Karena itu hasil juga dilaporkan pada jendela tanpa UNK ({{unkfree_test}} jendela, {{unkfree_alert_test}} ber-alert). Dua template baru saja mencakup {{unk_top2_share}} baris UNK: perilaku pencatatan sistem berubah (concept drift).

**8. Kenapa memilih LSTM dan GRU, bukan Transformer?**
Keduanya cukup untuk jendela pendek ({{window_size}} event) dan ringan ({{lstm_params}} dan {{gru_params}} parameter). Transformer kami sebut sebagai alternatif; kami tidak mengujinya.

**9. Akurasi {{lstm_test_top1}}. Hebat, bukan?**
Tidak. Mengulang event terakhir saja mencapai {{repeat_last_test_top1}} dan bigram {{bigram_test_top1}}, lebih tinggi daripada LSTM.

**10. Lalu apa manfaat model deep learning?**
Pada posisi saat event berubah (tanpa UNK) LSTM {{lstm_test_unk_free_top1_on_changes}} dibanding bigram {{bigram_test_unk_free_top1_on_changes}}, dan embedding-nya memberi NMI tag lebih tinggi ({{lstm_nmi}} vs {{bow_nmi}}).

**11. Kenapa LSTM dipilih padahal top-1 uji GRU lebih tinggi?**
Pilihan hanya boleh memakai validasi: loss validasi LSTM {{lstm_val_loss}} lebih rendah daripada GRU {{gru_val_loss}}. Memilih berdasarkan uji akan bias.

**12. Untuk apa GPU dipakai?**
Melatih kedua model: {{lstm_seconds}} dan {{gru_seconds}} detik pada {{train_gpu}}. Klasterisasi, pola, evaluasi, dan aplikasi berjalan di CPU.

**13. Bagaimana k dipilih? Kenapa k LSTM {{lstm_k}}?**
Silhouette validasi tertinggi dari rentang yang dicoba; maksimumnya {{k_max}}, jadi k LSTM berada di batas dan mungkin bukan optimum.

**14. TF-IDF+SVD silhouette-nya lebih tinggi ({{tfidf_svd_silhouette}}). Berarti lebih baik?**
Lebih rapi bentuknya, tetapi NMI tag-nya {{tfidf_svd_nmi}}, di bawah LSTM {{lstm_nmi}}. Silhouette tidak mengukur kesesuaian dengan alert.

**15. Purity {{lstm_purity}} tinggi sekali, kan?**
Menyatukan semua jendela dalam satu klaster sudah memberi {{majority_purity}}, karena alert minoritas.

**16. Apa arti klaster kalian? Beri contoh.**
Klaster 38: {{c38_size}} jendela, {{c38_alert}} ber-alert, pesan kernel dihentikan. Klaster 34: {{c34_size}} jendela dengan {{c34_unk}} token UNK, jadi lebih mencerminkan "tidak dikenal" daripada satu jenis kejadian.

**17. Bisakah loss model mendeteksi anomali?**
Tidak. AUROC uji semua jendela {{auroc_lstm_test_all}} setara porsi UNK saja ({{auroc_unk_share_only_test_all}}); tanpa UNK {{auroc_lstm_test_unk_free}}.

**18. Lift {{rule1_lift}} dan confidence {{rule1_conf}}: berarti alert pasti terjadi?**
Hanya pada data kami yang dibuat seimbang. Aturan itu mencakup {{rule1_pre_share}} jendela pra-alert, dan pada periode akhir median lift aturan teratas turun menjadi {{hold_lift}}.

**19. Apa sumbangan lima referensi?**
[1] survei deep learning untuk log, [2] pendekatan tanpa label pada data log, [3] pengaruh ketidakseimbangan kelas, [6] klasterisasi untuk anomali log, [7] pendekatan BERT tanpa parser yang juga diuji pada BGL. Angka mereka tidak dibandingkan langsung karena tugasnya berbeda.

**20. Apa yang dilakukan aplikasi terhadap log baru, dan apa batasnya?**
Mengurai baris, mencocokkan template tanpa belajar, membuat jendela, menghitung embedding, memilih klaster terdekat, dan menampilkan pola yang cocok. Hasilnya gambaran kemiripan, bukan prediksi kegagalan.
