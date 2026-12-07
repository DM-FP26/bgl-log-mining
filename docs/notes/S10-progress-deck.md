# S10. Slide presentasi progres

## Apa yang dilakukan
Kami menyusun deck presentasi progres berbahasa Indonesia `reports/slides/progress-fp.pptx` dengan 13 slide untuk Pertemuan 14 (2 Desember 2026). Deck dibangun oleh `scripts/s10_build_slides.py` dari `configs/slides.yaml` (teks tim dan jadwal) dan `reports/results.json` (semua angka), lalu disunting tim. Urutan isinya: judul, tim dan pembagian tugas, latar belakang, potongan log mentah asli, dua penelitian pembanding, dataset, EDA, pra-pemrosesan, metode, hasil penambangan pola, hasil klasterisasi, rencana S07 sampai S09, dan daftar referensi.

## Kenapa dilakukan begitu
- Deck hanya melaporkan S00 sampai S06 karena itu yang sudah selesai dan bisa dijelaskan tim. S07 sampai S09 ditulis `menyusul` di slide rencana, bukan dikarang.
- Hanya dua makalah pembanding yang dipakai agar slide referensi tetap ringkas; daftar lengkap lima makalah tetap ada di `docs/references.md` untuk laporan.
- Semua angka dibaca langsung dari `reports/results.json` saat script berjalan, jadi tidak ada angka yang diketik ulang.
- Slide 4 (potongan log mentah) ditambahkan manual di file `.pptx`, karena script hanya membangun 12 slide dasar. Gambar aslinya disimpan sebagai `reports/slides/raw-log-example.png` agar sumbernya bisa diperiksa.

## Hasil utama
Sumber: `reports/results.json`, `configs/slides.yaml`, `reports/slides/progress-fp.pptx`.

1. Deck final berisi **13 slide**; judul dan nama tim diambil dari `configs/slides.yaml`.
2. Angka dataset yang tampil: **4.747.963 baris**, **396 template**, **474.795 jendela**.
3. Angka model: Top-1 LSTM data uji **95,77%** dan Bigram **96,27%** (semua jendela); pada subset bebas `UNK` LSTM **96,03%** melampaui Bigram **95,37%**; pada posisi perubahan bebas `UNK` LSTM **45,03%** melampaui Bigram **30,10%**.
4. Angka klaster: klaster LSTM `k=48` memberi NMI tag alert **0,0959**; HDBSCAN membuang **21,46%** jendela sebagai noise.
5. Angka pola: **83 aturan asosiasi** dan **293 pola berurutan**, dari **606 jendela pra-alert** dan **606 jendela kontrol**.

## Yang harus bisa dijelaskan teman satu tim
1. Asal setiap angka di slide: `reports/results.json` dan tabel/grafik di `reports/`; deck tidak punya angka sendiri.
2. Kenapa S07 sampai S09 tertulis `menyusul`: saat presentasi, evaluasi baru sebagian dan aplikasi serta laporan belum dibuat.
3. Kenapa slide log mentah penting: menunjukkan data aslinya tidak terstruktur, sehingga pra-pemrosesan masuk akal dijelaskan.

## Pertanyaan dosen yang mungkin
- Apakah angka di slide bisa dihitung ulang? → Bisa untuk 12 slide dasar lewat `python scripts/s10_build_slides.py`; slide 4 hanya ada di file `.pptx` yang di-commit.
- Kenapa Top-1 tinggi tetapi klaimnya rendah hati? → Repeat-last saja sudah **95,76%**, jadi keunggulan model baru terlihat saat event berubah atau bebas `UNK`.
- Mengapa hanya dua referensi? → Keputusan Nafi agar slide ringkas; lima referensi tetap dipakai di laporan.

## Hal yang tidak berjalan sesuai rencana
- `docs/04-lecturer-additions.md` menjadwalkan slide setelah aplikasi S08 selesai. Deck tetap dikerjakan lebih dulu atas keputusan Nafi, dengan cakupan hanya S00 sampai S06.
- Deck yang di-commit adalah versi suntingan tim (13 slide). Script `s10_build_slides.py` menghasilkan 12 slide dasar tanpa slide 4, sehingga menjalankan ulang script akan menghapus slide itu dan menggeser nomor halaman; slide 4 harus ditempel ulang setelah rebuild.
- `configs/slides.yaml` menandai S07 dan S08 `berjalan` per 2 Desember 2026; per hari ini S07 baru selesai sebagian.
