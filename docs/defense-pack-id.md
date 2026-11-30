# Paket Persiapan Presentasi dan Tanya Jawab (Bahasa Indonesia)

Tujuan: setiap anggota bisa menjelaskan bagiannya dengan percaya diri dan menjawab pertanyaan dosen. Jangan menghafal angka; pahami alurnya, angka bisa dilihat di laporan.

## Cara memakai paket ini

1. Baca "Cerita proyek dalam 60 detik" sampai bisa menceritakannya tanpa membaca.
2. Baca kartu peran milikmu dan kamus konsep.
3. Latihan bicara 2 menit tentang bagianmu, 3 kali, ke teman satu tim.
4. Latihan tanya jawab dengan `docs/mock-viva.md`: satu orang bertanya, yang lain menjawab bergantian.
5. Jangan menebak jawaban. Pakai naskah "kalau tidak tahu" di bagian akhir.

## Cerita proyek dalam 60 detik

Superkomputer Blue Gene/L mencatat setiap kejadian ke dalam log, jutaan baris teks yang berantakan. Kami mengambil 4.747.963 baris log itu dari Loghub, lalu mengubah teksnya menjadi urutan kejadian: baris yang mirip dikelompokkan menjadi satu "template" (396 template). Urutan kejadian dipotong menjadi jendela berisi 20 kejadian. Model LSTM dan GRU dilatih menebak kejadian berikutnya, dan "ingatan" internalnya dipakai sebagai sidik jari tiap jendela. Sidik jari LSTM kami klasterkan dengan K-Means (k = 48), dibandingkan dengan cara tanpa deep learning, dan dicek dengan label alert asli. Embedding LSTM paling cocok dengan tag alert, tetapi kecocokannya lemah (NMI 0,096). Kami juga menambang pola yang sering muncul sebelum alert, lalu membuat aplikasi Streamlit untuk mencobanya.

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
| Jendela (window) | Potongan 20 kejadian berturut-turut, seperti satu halaman cerita |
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
- Hasil utama: NMI tag LSTM 0,096 vs bag-of-events 0,041; 83 aturan sebelum alert; model setara baseline pada top-1
- Keterbatasan terbesar: concept drift, 60,5% token data uji tidak dikenal
- Kolaborasi: pelatihan di laptop GPU teman, sisanya di CPU
- **T:** Kenapa tidak klasifikasi saja karena ada label? **J:** Tujuan kami memahami struktur dan pola tanpa bergantung pada label; label dipakai untuk memeriksa apakah klaster bermakna.
- **T:** Apa kontribusi utama proyek? **J:** Alur lengkap dari log mentah ke klaster dan pola yang bisa dijelaskan, dengan perbandingan jujur terhadap baseline, plus aplikasi demo.
- **T:** Kalau diulang, apa yang diubah? **J:** Menangani event baru, membentuk jendela per node, memperluas rentang k, dan menguji beberapa seed pelatihan.

### Kartu: Pelatihan model
- Tugas model: menebak kejadian berikutnya di setiap posisi jendela
- Arsitektur: Embedding (64) → LSTM/GRU (2 lapis, hidden 128) → Linear
- Latih dengan data latih, early stopping pada validasi, uji hanya untuk pelaporan
- Top-1 semua jendela uji: LSTM 95,8%, GRU 96,0%, bigram 96,3%; tanpa UNK: 96,0%, 96,0%, 95,4%
- GPU NVIDIA GeForce RTX 5060 Laptop GPU dipakai untuk mempercepat: LSTM 98,2 detik, GRU 54,0 detik; hasil dikirim lewat GitHub
- **T:** Kenapa LSTM dan GRU? **J:** Keduanya standar untuk urutan; GRU lebih ringan (220.081 vs 277.937 parameter). LSTM menang pada loss validasi (0,371 vs 0,411), top-1 uji GRU sedikit lebih tinggi.
- **T:** Apa itu early stopping? **J:** Pelatihan berhenti saat loss validasi tidak membaik lagi supaya model tidak menghafal data latih.
- **T:** Apakah model melihat label alert saat belajar? **J:** Tidak. Hanya urutan kejadian.

### Kartu: Data dan pra-pemrosesan
- BGL dari Loghub, 4.747.963 baris, 7,34% alert
- Kotor: 34.470 pesan kosong, 116.659 baris tanpa node jelas, 59,3% baris FATAL bukan alert
- Drain3: baris mirip → satu template; 396 template
- Jendela 20, geser 10; split kronologis 70%/15%/15%
- Kamus hanya dari data latih supaya tidak bocor
- **T:** Apa yang dibersihkan? **J:** Karakter kontrol, spasi berlebih, pesan kosong diberi penanda; tidak ada baris yang dibuang (0 baris gagal diurai).
- **T:** Kenapa jendela 20? **J:** Cukup panjang untuk konteks dan cukup pendek untuk spesifik; pada ukuran 10/20/40 NMI tag LSTM 0,073 ± 0,022 / 0,077 ± 0,021 / 0,063 ± 0,025, jadi urutan rata-ratanya tetap, walaupun variasinya besar.
- **T:** Kenapa tidak diacak saat membagi data? **J:** Urutan waktu penting; acak membuat jendela tumpang tindih bocor ke data uji.

### Kartu: Pola dan klaster
- Pola: FP-Growth dan aturan asosiasi pada 606 jendela sebelum alert vs 606 jendela kontrol; PrefixSpan untuk urutan
- Klaster: K-Means (utama), HDBSCAN (eksploratif), k dipilih di validasi
- Pembanding: bag-of-events dan TF-IDF+SVD
- Contoh pola: bit sparing + total koreksi galat ddr; confidence 100%, lift 2,0, mencakup 8,4% jendela pra-alert
- Contoh klaster: klaster 38, 518 jendela, 100,0% ber-alert (kernel dihentikan)
- **T:** Bagaimana memilih k? **J:** Beberapa k dicoba, silhouette validasi tertinggi dipilih; k LSTM = 48, yaitu batas atas rentang, dan itu kami akui sebagai keterbatasan.
- **T:** Apa arti lift 2,0? **J:** Confidence aturan itu dua kali peluang dasar 50% pada data seimbang; itu nilai maksimum dan bukan peluang di dunia nyata.
- **T:** Apakah klasternya bermakna? **J:** Sebagian: NMI 0,096 jauh di atas label acak (0,0019) tetapi tetap lemah.

### Kartu: Evaluasi dan demo
- Metrik internal (silhouette, DB, CH) dan eksternal (NMI, ARI) pada data uji
- 3 seed, LSTM: NMI alert 0,048 ± 0,008, ARI -0,057 ± 0,017
- Label diacak: NMI paling tinggi 0,0019
- Demo Streamlit: urutan klik di `docs/notes/S08-app.md`
- Keterbatasan: concept drift, kecocokan klaster lemah, loss bukan detektor alert, cakupan pola rendah, satu dataset
- **T:** Kenapa hasil validasi dan uji berbeda? **J:** Periode uji berbeda: token UNK 2,2% → 60,5% dan rasio alert 6,47% → 8,43%.
- **T:** Apakah model ini bisa memprediksi kegagalan? **J:** Tidak; AUROC loss pada uji tanpa UNK hanya 0,464. Kami hanya menunjukkan asosiasi.
- **T:** Apa yang ditampilkan aplikasi? **J:** Ringkasan, EDA, peta klaster, pola, halaman coba model, dan batasan.

## Tanya jawab umum (tambahan)

1. **Kenapa dataset ini?** Log mentah tak terstruktur, jutaan baris, dari sistem nyata, dipublikasikan dengan paper (Loghub, IEEE ISSRE 2023), bukan dari Kaggle.
2. **Kenapa deep learning di tugas klasterisasi?** Untuk representasi urutan yang menangkap konteks; NMI tag LSTM 0,096, GRU 0,079, bag-of-events 0,041, TF-IDF+SVD 0,036.
3. **Apa peran lima referensi jurnal?** Survei deep learning untuk log [1], pendekatan tanpa label [2], ketidakseimbangan kelas [3], klasterisasi [6], alternatif BERT [7].
4. **Apa itu data kotor di sini?** Pesan kosong (34.470), node tidak jelas (116.659), kolom hilang (324), level yang tidak sejalan dengan label.
5. **Kenapa HDBSCAN tidak dipakai di aplikasi?** Implementasi yang kami pakai tidak punya fungsi prediksi untuk data baru; noise-nya 21,46%.
6. **Bagaimana mencegah kebocoran data?** Split kronologis dengan jeda, kamus, scaler, dan klaster hanya dari data latih. Catatan: Drain3 melihat seluruh aliran tanpa label.
7. **Kenapa alert tidak dijadikan target?** Alert jarang dan menggerombol; kami fokus pada struktur dan pola, lalu memakai alert untuk validasi.
8. **Berapa lama pelatihan, perangkat apa?** LSTM 98,2 detik dan GRU 54,0 detik pada NVIDIA GeForce RTX 5060 Laptop GPU; seed 42.
9. **Apa kelemahan terbesar?** Concept drift: 60,5% token data uji tidak dikenal.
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
