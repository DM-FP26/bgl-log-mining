# S08. Aplikasi Streamlit

## Apa yang dilakukan
Kami membuat aplikasi demo enam halaman. Aplikasi membaca angka dan gambar dari berkas hasil, lalu bisa menerima baris log mentah dan menunjukkan klaster serta pola yang cocok. "Deploy model" di sini berarti model dijalankan di laptop sendiri lewat peramban.

## Kenapa dilakukan begitu
Aplikasi hanya memakai berkas yang ada di repositori, berjalan di CPU, dan tanpa internet saat dipakai. Drain3 hanya **mencocokkan** pesan dengan template lama (seperti mencari kata di kamus tanpa menambah kata baru), jadi template tidak berubah saat demo.

## Hasil utama
- `scripts/s08_app_selftest.py` lulus untuk 10 contoh: token dan klaster sama dengan proses offline.
- Uji acak 200.000 baris: pencocokan template sama 100% dengan hasil S02 (dicek sekali saat pengembangan).
- Diuji dari salinan bersih dengan lingkungan Python baru; enam halaman tampil tanpa error. Tangkapan layar: `reports/figures/app_*.png`.

## Naskah demo lima langkah
Jalankan `streamlit run app/streamlit_app.py`.
1. **Ringkasan:** sebut jumlah baris, template, dan empat hasil utama, termasuk keterbatasannya.
2. **Coba Model**, pilih **contoh nomor 2** (jendela 410144, KERNTERM): masuk klaster 38 yang seluruh jendela ujinya ber-alert.
3. Pilih **contoh nomor 5** (jendela 404338, KERNMC): ada alert, tetapi masuk klaster 43 yang hanya 3,8% alert. Ini contoh gagal yang jujur.
4. **Penjelajah Klaster:** ganti warna ke "Alert", lalu buka klaster 34 dan jelaskan peringatan token tak dikenal.
5. **Pola** lalu **Tentang & Batasan:** tunjukkan satu aturan, tegaskan "asosiasi, bukan sebab-akibat", dan tutup dengan batasan.

Cadangan: di "Tempel atau unggah log", tempel kurang dari 20 baris untuk memperlihatkan pesan error yang jelas.

## Yang harus bisa dijelaskan teman satu tim
1. Alur: baris → template → ID → jendela 20 event → embedding → klaster terdekat.
2. UNK adalah event yang tidak ada di data latih; jika banyak UNK, hasil klaster kurang bermakna.
3. Persentase alert klaster adalah gambaran data uji, bukan peluang kegagalan.

## Pertanyaan dosen yang mungkin
- Apakah aplikasi belajar dari input baru? → Tidak; semua model dan template tetap.

## Hal yang tidak berjalan sesuai rencana
Selain `pip install -r requirements.txt`, skrip uji memerlukan `pip install -e . --no-deps` (aplikasinya sendiri tidak). Nama anggota tim belum diisi (`app.team` di `configs/default.yaml`). Pengujian dilakukan di Linux; Windows belum dicoba.
