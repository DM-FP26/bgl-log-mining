# Latihan tanya jawab (20 pertanyaan sulit)

Angka berasal dari `reports/results.json` dan `reports/tables/`. Jawab dengan kata sendiri.

**1. Header log kalian punya kolom. Kenapa disebut data tak terstruktur?**
Header memang terstruktur, tetapi isi yang dianalisis adalah pesan teks bebas (median 26, maksimum 838 karakter). Strukturnya baru kami bentuk lewat Drain3.

**2. Apa bukti datanya kotor padahal baris gagal urai 0?**
Kotornya pada isi: 34.470 pesan kosong, 116.659 baris tanpa node jelas, 324 baris kehilangan satu kolom, dan 8 baris berkarakter non-ASCII.

**3. Kenapa tidak memakai level FATAL sebagai label?**
Dari 855.501 baris FATAL, 507.103 (59,3%) bukan alert, jadi level tidak sama dengan label.

**4. Bagaimana Drain3 bekerja, dan kenapa perlu masking?**
Drain mengelompokkan pesan mirip lewat pohon berkedalaman tetap. Angka, alamat, dan lokasi diganti penanda agar pesan yang hanya beda angka tidak menjadi template berbeda. Hasilnya 396 template dari 358.360 pesan unik.

**5. Drain3 dilatih pada seluruh data. Bukankah itu bocor?**
Sebagian ya: pembentukan template melihat periode uji, walaupun tanpa label. Kamus model hanya dari data latih, sehingga event baru tetap menjadi UNK. Ini kami tulis sebagai keterbatasan.

**6. Kenapa split kronologis, bukan acak?**
Jendela bertetangga berbagi baris dan alert menggerombol; split acak menaruh data hampir kembar di latih dan uji sehingga skor tampak lebih baik dari kenyataan.

**7. 60,5% token uji tidak dikenal. Apakah evaluasinya masih berarti?**
Karena itu hasil juga dilaporkan pada jendela tanpa UNK (25.356 jendela, 1.056 ber-alert). Dua template baru saja mencakup 62,7% baris UNK: perilaku pencatatan sistem berubah (concept drift).

**8. Kenapa memilih LSTM dan GRU, bukan Transformer?**
Keduanya cukup untuk jendela pendek (20 event) dan ringan (277.937 dan 220.081 parameter). Transformer kami sebut sebagai alternatif; kami tidak mengujinya.

**9. Akurasi 95,8%. Hebat, bukan?**
Tidak. Mengulang event terakhir saja mencapai 95,8% dan bigram 96,3%, lebih tinggi daripada LSTM.

**10. Lalu apa manfaat model deep learning?**
Pada posisi saat event berubah (tanpa UNK) LSTM 45,0% dibanding bigram 30,1%, dan embedding-nya memberi NMI tag lebih tinggi (0,096 vs 0,041).

**11. Kenapa LSTM dipilih padahal top-1 uji GRU lebih tinggi?**
Pilihan hanya boleh memakai validasi: loss validasi LSTM 0,371 lebih rendah daripada GRU 0,411. Memilih berdasarkan uji akan bias.

**12. Untuk apa GPU dipakai?**
Melatih kedua model: 98,2 dan 54,0 detik pada NVIDIA GeForce RTX 5060 Laptop GPU. Klasterisasi, pola, evaluasi, dan aplikasi berjalan di CPU.

**13. Bagaimana k dipilih? Kenapa k LSTM 48?**
Silhouette validasi tertinggi dari rentang yang dicoba; maksimumnya 48, jadi k LSTM berada di batas dan mungkin bukan optimum.

**14. TF-IDF+SVD silhouette-nya lebih tinggi (0,891). Berarti lebih baik?**
Lebih rapi bentuknya, tetapi NMI tag-nya 0,036, di bawah LSTM 0,096. Silhouette tidak mengukur kesesuaian dengan alert.

**15. Purity 92,3% tinggi sekali, kan?**
Menyatukan semua jendela dalam satu klaster sudah memberi 91,6%, karena alert minoritas.

**16. Apa arti klaster kalian? Beri contoh.**
Klaster 38: 518 jendela, 100,0% ber-alert, pesan kernel dihentikan. Klaster 34: 43.870 jendela dengan 96,8% token UNK, jadi lebih mencerminkan "tidak dikenal" daripada satu jenis kejadian.

**17. Bisakah loss model mendeteksi anomali?**
Tidak. AUROC uji semua jendela 0,583 setara porsi UNK saja (0,591); tanpa UNK 0,464.

**18. Lift 2,0 dan confidence 100%: berarti alert pasti terjadi?**
Hanya pada data kami yang dibuat seimbang. Aturan itu mencakup 8,4% jendela pra-alert, dan pada periode akhir median lift aturan teratas turun menjadi 1,77.

**19. Apa sumbangan lima referensi?**
[1] survei deep learning untuk log, [2] pendekatan tanpa label pada data log, [3] pengaruh ketidakseimbangan kelas, [6] klasterisasi untuk anomali log, [7] pendekatan BERT tanpa parser yang juga diuji pada BGL. Angka mereka tidak dibandingkan langsung karena tugasnya berbeda.

**20. Apa yang dilakukan aplikasi terhadap log baru, dan apa batasnya?**
Mengurai baris, mencocokkan template tanpa belajar, membuat jendela, menghitung embedding, memilih klaster terdekat, dan menampilkan pola yang cocok. Hasilnya gambaran kemiripan, bukan prediksi kegagalan.
